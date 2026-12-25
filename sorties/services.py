from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from configuration.services import get_parametre

from . import stock_gateway as stock_services
from .models import Reservation, Retour, Sortie


def creer_reservation(article, quantite, demandeur, date_expiration,
                      partielle_autorisee=False, besoin=''):
    """Crée une réservation et bloque la quantité dans le stock (BPMN Réservation)."""
    quantite = stock_services.verifier_quantite(quantite)

    if date_expiration <= timezone.now():
        raise ValidationError("La date d'expiration doit être dans le futur.")

    # Étape BPMN : « Vérifier le stock disponible »
    disponible = stock_services.quantite_disponible(article)

    # Gateway « Stock suffisant ? » puis « Réservation partielle autorisée ? »
    if disponible >= quantite:
        quantite_reservee = quantite
    elif partielle_autorisee and disponible > 0:
        quantite_reservee = disponible
    else:
        raise ValidationError("Quantité disponible insuffisante.")

    with transaction.atomic():
        reservation = Reservation.objects.create(
            article=article,
            quantite_demandee=quantite,
            quantite_reservee=quantite_reservee,
            reservation_partielle_autorisee=partielle_autorisee,
            besoin=besoin,
            date_expiration=date_expiration,
            demandeur=demandeur,
        )
        # Étape BPMN : « Bloquer la quantité réservée »
        stock_services.reserver(article, quantite_reservee)

    return reservation


def _liberer(reservation, nouveau_statut):
    """Libère le stock bloqué et change le statut de la réservation."""
    if reservation.statut != 'ACTIVE':
        raise ValidationError("Seule une réservation active peut être libérée.")

    with transaction.atomic():
        stock_services.liberer(reservation.article, reservation.quantite_reservee)
        reservation.statut = nouveau_statut
        reservation.save()

    return reservation


def annuler_reservation(reservation):
    """Annule une réservation active."""
    if reservation.sorties.filter(statut__in=Sortie.EN_COURS).exists():
        raise ValidationError("Une sortie est en cours sur cette réservation.")
    return _liberer(reservation, 'ANNULEE')


def expirer_reservations():
    """Libère les réservations actives dont la date est dépassée. Retourne leur nombre."""
    reservations = Reservation.objects.filter(
        statut='ACTIVE', date_expiration__lt=timezone.now()
    ).exclude(sorties__statut__in=Sortie.EN_COURS)
    nombre = 0
    for reservation in reservations:
        _liberer(reservation, 'EXPIREE')
        nombre += 1
    return nombre


def lister_reservations(statut=None):
    """Liste les réservations, filtrées par statut si demandé."""
    reservations = Reservation.objects.select_related('article', 'demandeur')
    if statut:
        reservations = reservations.filter(statut=statut)
    return reservations

# ---------------------------------------------------------------- Sortie

def creer_sortie(article, quantite, demandeur, motif='', reservation=None):
    """Enregistre une demande de sortie (BPMN Sortie)."""
    quantite = stock_services.verifier_quantite(quantite)
    disponible = stock_services.quantite_disponible(article)

    if reservation:
        if reservation.article_id != article.pk:
            raise ValidationError("La réservation concerne un autre article.")
        if reservation.statut != 'ACTIVE' or reservation.date_expiration <= timezone.now():
            raise ValidationError("La réservation n'est plus active.")
        if reservation.sorties.filter(statut__in=Sortie.EN_COURS).exists():
            raise ValidationError("Une sortie est déjà en cours pour cette réservation.")
        if quantite > reservation.quantite_reservee:
            raise ValidationError("La quantité dépasse la quantité réservée.")
    elif quantite > disponible:
        raise ValidationError("Quantité disponible insuffisante.")

    # Gateway « Validation requise ? »
    seuil = get_parametre('SORTIE_SEUIL_VALIDATION')
    statut = 'EN_ATTENTE' if quantite > seuil else 'APPROUVEE'
    return Sortie.objects.create(
        article=article, quantite=quantite, demandeur=demandeur,
        motif=motif, reservation=reservation, statut=statut)


def _verrouiller(objet, *statuts):
    """Relit l'objet en le verrouillant et vérifie son statut."""
    objet = type(objet).objects.select_for_update().get(pk=objet.pk)
    if objet.statut not in statuts:
        raise ValidationError(
            f"Action impossible : statut « {objet.get_statut_display()} ».")
    return objet


@transaction.atomic
def valider_sortie(sortie, validateur, approuvee):
    sortie = _verrouiller(sortie, 'EN_ATTENTE')
    sortie.statut = 'APPROUVEE' if approuvee else 'REFUSEE'
    sortie.validateur = validateur
    sortie.save()
    return sortie


@transaction.atomic
def confirmer_sortie(sortie):
    """Confirme la sortie préparée et met à jour le stock."""
    sortie = _verrouiller(sortie, 'APPROUVEE')
    reservation = sortie.reservation
    if reservation:
        _liberer(reservation, 'UTILISEE')
    if sortie.quantite > stock_services.quantite_disponible(sortie.article):
        raise ValidationError("Quantité disponible insuffisante.")
    stock_services.sortir(sortie.article, sortie.quantite)
    sortie.statut = 'CONFIRMEE'
    sortie.date_confirmation = timezone.now()
    sortie.save()
    return sortie


# ---------------------------------------------------------------- Retours

def quantite_retournable(sortie):
    """Quantité sortie moins les retours non refusés."""
    retours = sortie.retours.exclude(statut='REFUSE')
    return sortie.quantite - sum((r.quantite for r in retours), Decimal('0'))


@transaction.atomic
def creer_retour(sortie, quantite, demandeur, motif):
    """Demande de retour ; la conformité porte sur la sortie d'origine."""
    quantite = stock_services.verifier_quantite(quantite)
    sortie = _verrouiller(sortie, 'CONFIRMEE')
    if quantite > quantite_retournable(sortie):
        raise ValidationError("La quantité dépasse ce qui peut être retourné.")
    return Retour.objects.create(
        sortie=sortie, quantite=quantite, demandeur=demandeur, motif=motif)


@transaction.atomic
def decider_retour(retour, accepte):
    retour = _verrouiller(retour, 'DEMANDE')
    retour.statut = 'ACCEPTE' if accepte else 'REFUSE'
    retour.save()
    return retour


@transaction.atomic
def controler_retour(retour, bon_etat):
    """Bon état : remise en stock. Sinon : rebut, le stock ne change pas."""
    retour = _verrouiller(retour, 'ACCEPTE')
    if bon_etat:
        stock_services.entrer(retour.sortie.article, retour.quantite)
    retour.statut = 'EN_STOCK' if bon_etat else 'REBUT'
    retour.date_controle = timezone.now()
    retour.save()
    return retour
