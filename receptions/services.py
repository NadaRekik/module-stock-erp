"""Règles métier des BPMN Réception et Mise en stock.

Fonctions réutilisables par les autres modules (ex. Retours, Transfert) :
entrer_en_stock(), proposer_emplacement() et ranger().
"""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import DecimalField, F, Sum, Value
from django.db.models.functions import Coalesce
from django.utils import timezone

from articles.models import Article
from configuration.services import get_parametre
from lots.models import Lot

from .models import (
    DerogationCapacite, Emplacement, LigneReception, MouvementStock,
    Notification, Reception, StockEmplacement,
)


class CapaciteDepassee(ValidationError):
    """L'emplacement est trop petit : il faut une dérogation."""


# ---------------------------------------------------------------- Réception

def _verrouiller(reception, statut_attendu):
    """Relit la réception en base et refuse une étape faite deux fois ou hors ordre."""
    reception = Reception.objects.select_for_update().get(pk=reception.pk)
    if reception.statut != statut_attendu:
        raise ValidationError(
            f"Étape impossible : la réception est au statut « {reception.get_statut_display()} »."
        )
    return reception


@transaction.atomic
def enregistrer_comptage(reception, lignes, utilisateur):
    """Étape « Compter la marchandise », puis « Contrôle qualité activé ? »."""
    reception = _verrouiller(reception, 'A_COMPTER')
    for ligne in lignes:
        if ligne.quantite_recue is None:
            raise ValidationError("La quantité reçue est obligatoire sur chaque ligne.")
        ligne.save(update_fields=['quantite_recue', 'etat'])

    if get_parametre('QUALITE_CONTROLE_ACTIF'):
        reception.statut = 'A_CONTROLER'
        reception.save(update_fields=['statut'])
        return reception
    return _verifier_conformite(reception, utilisateur)


@transaction.atomic
def enregistrer_controle(reception, lignes, utilisateur):
    """Étape « Effectuer le contrôle qualité »."""
    reception = _verrouiller(reception, 'A_CONTROLER')
    for ligne in lignes:
        if ligne.qualite_conforme is None:
            raise ValidationError("Indique le résultat du contrôle sur chaque ligne.")
        ligne.save(update_fields=['qualite_conforme', 'commentaire_qualite'])
    return _verifier_conformite(reception, utilisateur)


def _verifier_conformite(reception, utilisateur):
    """Gateways « Marchandise conforme ? » puis « Gestion par lots activée ? »."""
    if not all(ligne.conforme for ligne in reception.lignes.all()):
        reception.statut = 'NON_CONFORME'
    elif get_parametre('LOTS_ACTIVE'):
        reception.statut = 'A_LOTIR'
    else:
        return _finaliser(reception, utilisateur)
    reception.save(update_fields=['statut'])
    return reception


@transaction.atomic
def declarer_ecart(reception, motif):
    """Étape « Déclarer l'écart » : rien n'entre en stock, le fournisseur est notifié."""
    reception = _verrouiller(reception, 'NON_CONFORME')
    if not motif.strip():
        raise ValidationError("La description de l'écart est obligatoire.")
    reception.motif_ecart = motif.strip()
    reception.statut = 'ECART_NOTIFIE'
    reception.save(update_fields=['motif_ecart', 'statut'])
    Notification.objects.create(
        destinataire='FOURNISSEUR', reception=reception,
        message=f"Écart sur la commande {reception.numero_commande} : {reception.motif_ecart}",
    )
    return reception


@transaction.atomic
def enregistrer_lots(reception, lignes, utilisateur):
    """Étape « Saisir le numéro de lot et la date de péremption »."""
    reception = _verrouiller(reception, 'A_LOTIR')
    for ligne in lignes:
        if not ligne.numero_lot.strip():
            raise ValidationError("Le numéro de lot est obligatoire sur chaque ligne.")
        ligne.numero_lot = ligne.numero_lot.strip()
        ligne.lot = _trouver_ou_creer_lot(ligne)
        ligne.save(update_fields=['numero_lot', 'date_peremption', 'lot'])
    return _finaliser(reception, utilisateur)


def _trouver_ou_creer_lot(ligne):
    lot, cree = Lot.objects.get_or_create(
        article=ligne.article, numero_lot=ligne.numero_lot,
        defaults={'date_peremption': ligne.date_peremption},
    )
    if not cree and lot.date_peremption != ligne.date_peremption:
        raise ValidationError(
            f"Le lot {lot.numero_lot} existe déjà avec une autre date de péremption."
        )
    return lot


def _finaliser(reception, utilisateur):
    """Bon de réception, entrée en stock et notification de la comptabilité."""
    maintenant = timezone.now()
    reception.numero_bon = f"BR-{timezone.localtime(maintenant).year}-{reception.pk:05d}"
    reception.date_reception = maintenant
    reception.statut = 'RECUE'
    reception.save(update_fields=['numero_bon', 'date_reception', 'statut'])

    for ligne in reception.lignes.select_related('article', 'lot'):
        entrer_en_stock(
            ligne.article, ligne.quantite_recue, utilisateur,
            lot=ligne.lot, reference=reception.numero_bon,
        )
    Notification.objects.create(
        destinataire='COMPTABILITE', reception=reception,
        message=f"Bon {reception.numero_bon} : commande {reception.numero_commande} "
                f"de {reception.fournisseur} reçue.",
    )
    return reception


def _verifier_lot(article, lot):
    # Règle entre deux tables : une contrainte CHECK ne peut pas la vérifier.
    if lot and lot.article_id != article.pk:
        raise ValidationError(f"Le lot {lot.numero_lot} n'appartient pas à cet article.")


@transaction.atomic
def entrer_en_stock(article, quantite, utilisateur, lot=None, reference=''):
    """Augmente le stock de l'article (et du lot) et trace le mouvement."""
    quantite = Decimal(quantite)
    if quantite <= 0:
        raise ValidationError("La quantité doit être strictement positive.")
    _verifier_lot(article, lot)
    # F() : l'addition est faite par la base, donc sans perte si deux entrées se croisent.
    Article.objects.filter(pk=article.pk).update(stock_actuel=F('stock_actuel') + quantite)
    if lot:
        Lot.objects.filter(pk=lot.pk).update(quantite=F('quantite') + quantite)
    return MouvementStock.objects.create(
        type_mouvement='ENTREE', article=article, lot=lot, quantite=quantite,
        reference=reference, utilisateur=utilisateur,
    )


# ------------------------------------------------------------ Mise en stock

def emplacements_avec_capacite():
    """Emplacements actifs avec `occupe` et `libre` calculés."""
    decimal = DecimalField(max_digits=12, decimal_places=3)
    return Emplacement.objects.filter(actif=True).annotate(
        occupe=Coalesce(Sum('contenu__quantite'), Value(Decimal('0')), output_field=decimal),
    ).annotate(libre=F('capacite') - F('occupe'))


def proposer_emplacement(article, quantite):
    """Emplacement où tout rentre : d'abord là où l'article est déjà, puis le plus ajusté.

    Retourne None si aucun emplacement n'a assez de place.
    """
    deja_la = set(
        StockEmplacement.objects.filter(article=article, quantite__gt=0)
        .values_list('emplacement_id', flat=True)
    )
    possibles = [e for e in emplacements_avec_capacite() if e.libre >= quantite]
    return min(possibles, key=lambda e: (e.pk not in deja_la, e.libre, e.code), default=None)


@transaction.atomic
def ranger(article, quantite, emplacement, utilisateur, lot=None, reference='', derogation=False):
    """Met à jour l'emplacement et trace le mouvement ; lève CapaciteDepassee si trop plein."""
    quantite = Decimal(quantite)
    if quantite <= 0:
        raise ValidationError("La quantité doit être strictement positive.")
    _verifier_lot(article, lot)
    emplacement = Emplacement.objects.select_for_update().get(pk=emplacement.pk)
    if not emplacement.actif:
        raise ValidationError(f"L'emplacement {emplacement.code} n'est pas actif.")
    occupe = emplacement.contenu.aggregate(total=Sum('quantite'))['total'] or Decimal('0')
    if occupe + quantite > emplacement.capacite and not derogation:
        raise CapaciteDepassee(f"Capacité de l'emplacement {emplacement.code} dépassée.")

    contenu, _ = StockEmplacement.objects.get_or_create(
        emplacement=emplacement, article=article, lot=lot
    )
    StockEmplacement.objects.filter(pk=contenu.pk).update(quantite=F('quantite') + quantite)
    return MouvementStock.objects.create(
        type_mouvement='RANGEMENT', article=article, lot=lot, emplacement=emplacement,
        quantite=quantite, reference=reference, utilisateur=utilisateur,
    )


def _verrouiller_ligne(ligne):
    # La réception est verrouillée en premier : une seule mise en stock à la fois.
    _verrouiller(ligne.reception, 'RECUE')
    ligne = LigneReception.objects.select_related('reception', 'article', 'lot').get(pk=ligne.pk)
    if ligne.emplacement_id:
        raise ValidationError("Cette ligne est déjà rangée.")
    return ligne


def _ranger_ligne(ligne, emplacement, utilisateur, derogation=False):
    ranger(
        ligne.article, ligne.quantite_recue, emplacement, utilisateur,
        lot=ligne.lot, reference=ligne.reception.numero_bon, derogation=derogation,
    )
    ligne.emplacement = emplacement
    ligne.save(update_fields=['emplacement'])
    if not ligne.reception.lignes.filter(emplacement__isnull=True).exists():
        Reception.objects.filter(pk=ligne.reception_id).update(statut='RANGEE')


@transaction.atomic
def confirmer_emplacement(ligne, emplacement, utilisateur):
    """Range la ligne. Retourne None, ou la dérogation créée si la capacité est dépassée."""
    ligne = _verrouiller_ligne(ligne)
    if ligne.derogation_en_attente:
        raise ValidationError("Une dérogation est déjà en attente pour cette ligne.")
    try:
        _ranger_ligne(ligne, emplacement, utilisateur)
    except CapaciteDepassee:
        return DerogationCapacite.objects.create(
            ligne=ligne, ligne_en_attente=ligne, emplacement=emplacement,
            demandeur=utilisateur,
        )
    return None


@transaction.atomic
def decider_derogation(derogation, accordee, utilisateur):
    """Accordée : la ligne est rangée. Refusée : elle redevient à réaffecter."""
    ligne = _verrouiller_ligne(derogation.ligne)
    derogation = DerogationCapacite.objects.select_for_update().get(pk=derogation.pk)
    if derogation.statut != 'EN_ATTENTE':
        raise ValidationError("Cette dérogation a déjà été traitée.")
    derogation.statut = 'ACCORDEE' if accordee else 'REFUSEE'
    derogation.decideur = utilisateur
    derogation.date_decision = timezone.now()
    derogation.ligne_en_attente = None
    derogation.save(update_fields=[
        'statut', 'decideur', 'date_decision', 'ligne_en_attente'])
    if accordee:
        _ranger_ligne(ligne, derogation.emplacement, utilisateur, derogation=True)
    return derogation
