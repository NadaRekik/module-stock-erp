"""Règles des BPMN Inventaire, Transfert interne et Réapprovisionnement."""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from articles.models import Article
from configuration.services import get_parametre
from receptions.models import Emplacement, StockEmplacement
from sorties.models import Reservation

from .models import DemandeAchat, Inventaire, LigneInventaire, Seuil, Transfert


def _verrouiller(objet, *statuts):
    objet = type(objet).objects.select_for_update().get(pk=objet.pk)
    if objet.statut not in statuts:
        raise ValidationError(f"Action impossible : statut « {objet.get_statut_display()} ».")
    return objet


def _total(queryset):
    return queryset.aggregate(total=Sum("quantite"))["total"] or Decimal("0")


# ---------------------------------------------------------------- Inventaire

@transaction.atomic
def generer_fiche(inventaire):
    """Une ligne par article et par emplacement occupé."""
    inventaire = _verrouiller(inventaire, "EN_COURS")
    stocks = StockEmplacement.objects.filter(quantite__gt=0).values_list(
        "article_id", "emplacement_id").distinct()
    nombre = 0
    for article_id, emplacement_id in stocks:
        if not inventaire.lignes.filter(
                article_id=article_id, emplacement_id=emplacement_id).exists():
            LigneInventaire.objects.create(
                inventaire=inventaire, article_id=article_id, emplacement_id=emplacement_id)
            nombre += 1
    return nombre


@transaction.atomic
def terminer_comptage(inventaire):
    """Calcule les écarts : clôture, recomptage (une seule fois) ou validation."""
    inventaire = _verrouiller(inventaire, *Inventaire.SAISIE)
    lignes = list(inventaire.lignes.all())
    if not lignes or any(ligne.quantite_comptee is None for ligne in lignes):
        raise ValidationError("Saisissez toutes les quantités comptées.")
    seuil = get_parametre("INVENTAIRE_SEUIL_ECART") / 100
    ecarts = [ligne for ligne in lignes if ligne.ecart()]
    if not ecarts:
        inventaire.statut = "CLOTURE"
    elif inventaire.statut == "EN_COURS" and any(
            abs(l.ecart()) > seuil * l.quantite_theorique for l in ecarts):
        inventaire.statut = "RECOMPTAGE"
    else:
        inventaire.statut = "A_VALIDER"
    inventaire.save()
    return inventaire


@transaction.atomic
def valider_ecarts(inventaire):
    """Clôture. Le stock n'est pas modifié : c'est le rôle de l'Ajustement."""
    inventaire = _verrouiller(inventaire, "A_VALIDER")
    inventaire.statut = "CLOTURE"
    inventaire.save()
    return inventaire


def stock_en_comptage(article, *emplacements):
    """Vrai si un inventaire ouvert compte cet article à l'un de ces emplacements."""
    lignes = LigneInventaire.objects.filter(
        inventaire__statut__in=Inventaire.OUVERTS, article=article)
    return any(l.emplacement_id is None or l.emplacement_id in
               [e.pk for e in emplacements] for l in lignes)


# ---------------------------------------------------------------- Transfert

def disponible_a_la_source(transfert):
    stocks = StockEmplacement.objects.filter(article=transfert.article)
    ici = _total(stocks.filter(emplacement=transfert.source, lot=transfert.lot))
    ailleurs = _total(stocks) - ici
    reserve = Reservation.objects.filter(
        article=transfert.article, statut="ACTIVE"
    ).aggregate(total=Sum("quantite_reservee"))["total"] or Decimal("0")
    return max(ici - max(reserve - ailleurs, Decimal("0")), Decimal("0"))


@transaction.atomic
def valider_transfert(transfert):
    """Sortie de la source : la marchandise est en transit."""
    transfert = _verrouiller(transfert, "A_VALIDER")
    list(Emplacement.objects.select_for_update().filter(
        pk__in=[transfert.source_id, transfert.destination_id]).order_by("pk"))
    transfert.clean()
    if stock_en_comptage(transfert.article, transfert.source, transfert.destination):
        raise ValidationError("Un inventaire est en cours : mouvements bloqués.")
    disponible = disponible_a_la_source(transfert)
    if transfert.quantite > disponible:
        raise ValidationError(
            f"Disponible à la source : {disponible}. Réduisez la quantité ou annulez.")
    destination = transfert.destination
    if not destination.actif:
        raise ValidationError("L'emplacement de destination n'est pas actif.")
    attendu = _total(Transfert.objects.filter(destination=destination, statut="EN_TRANSIT"))
    if _total(destination.contenu) + attendu + transfert.quantite > destination.capacite:
        raise ValidationError("Capacité de l'emplacement de destination dépassée.")
    stock = StockEmplacement.objects.get(
        emplacement=transfert.source, article=transfert.article, lot=transfert.lot)
    stock.quantite -= transfert.quantite
    stock.save()
    transfert.statut = "EN_TRANSIT"
    transfert.save()
    return transfert


@transaction.atomic
def recevoir_transfert(transfert):
    """Entrée à la destination. Un manque est signalé pour l'Ajustement."""
    transfert = _verrouiller(transfert, "EN_TRANSIT")
    recue = transfert.quantite_recue
    if recue is None or recue > transfert.quantite:
        raise ValidationError(
            "Saisissez la quantité reçue (au plus la quantité envoyée) et enregistrez.")
    if stock_en_comptage(transfert.article, transfert.destination):
        raise ValidationError("Un inventaire est en cours : mouvements bloqués.")
    stock, _ = StockEmplacement.objects.get_or_create(
        emplacement=transfert.destination, article=transfert.article, lot=transfert.lot)
    stock.quantite += recue
    stock.save()
    transfert.statut = "TERMINE" if recue == transfert.quantite else "NON_CONFORME"
    transfert.save()
    return transfert


@transaction.atomic
def annuler_transfert(transfert):
    transfert = _verrouiller(transfert, "A_VALIDER")
    transfert.statut = "ANNULE"
    transfert.save()
    return transfert


# ---------------------------------------------------------------- Réapprovisionnement

@transaction.atomic
def proposer_reappro(article):
    """Crée une proposition si le minimum est atteint et rien n'est déjà en cours."""
    article = Article.objects.select_for_update().get(pk=article.pk)
    seuil = Seuil.objects.filter(article=article).first()
    if (seuil is None or not article.seuil_atteint or DemandeAchat.objects.filter(
            article=article, statut__in=DemandeAchat.OUVERTES).exists()):
        return None
    return DemandeAchat.objects.create(article=article, quantite=seuil.quantite_a_commander)


@transaction.atomic
def decider_proposition(demande, validee):
    demande = _verrouiller(demande, "PROPOSEE")
    if validee and not (demande.fournisseur and demande.date_livraison_prevue):
        raise ValidationError(
            "Saisissez le fournisseur et la date de livraison prévue, puis enregistrez.")
    # L'envoi au fournisseur est simulé : seul le statut est enregistré.
    demande.statut = "COMMANDEE" if validee else "REFUSEE"
    demande.save()
    return demande


@transaction.atomic
def relancer(demande):
    demande = _verrouiller(demande, "COMMANDEE")
    if demande.date_livraison_prevue >= timezone.localdate():
        raise ValidationError("La livraison n'est pas encore en retard.")
    demande.date_relance = timezone.localdate()
    demande.save()
    return demande
