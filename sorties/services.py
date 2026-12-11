from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

# On importe le MODULE (pas les fonctions) : les fonctions de Salma sont
# appelées par leur nom prévu, sans être réécrites ici.
from stock import services as stock_services

from .models import Reservation


def creer_reservation(article, quantite, demandeur, date_expiration,
                      partielle_autorisee=False, besoin=''):
    """Crée une réservation et bloque la quantité dans le stock (BPMN Réservation)."""
    quantite = Decimal(quantite)

    if quantite <= 0:
        raise ValidationError("La quantité doit être strictement positive.")
    if date_expiration <= timezone.now():
        raise ValidationError("La date d'expiration doit être dans le futur.")

    # Étape BPMN : « Vérifier le stock disponible »
    # HYPOTHÈSE sur la signature de Salma : quantite_disponible(article) -> Decimal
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
        # HYPOTHÈSE sur la signature de Salma : reserver(article, quantite)
        stock_services.reserver(article, quantite_reservee)

    return reservation


def _liberer(reservation, nouveau_statut):
    """Libère le stock bloqué et change le statut de la réservation."""
    if reservation.statut != 'ACTIVE':
        raise ValidationError("Seule une réservation active peut être libérée.")

    with transaction.atomic():
        # TODO Salma : le contrat ne prévoit que reserver(). Il faut une
        # fonction qui débloque la quantité (par ex. liberer(article, quantite)).
        stock_services.liberer(reservation.article, reservation.quantite_reservee)
        reservation.statut = nouveau_statut
        reservation.save()

    return reservation


def annuler_reservation(reservation):
    """Annule une réservation active."""
    return _liberer(reservation, 'ANNULEE')


def expirer_reservations():
    """Libère les réservations actives dont la date est dépassée. Retourne leur nombre."""
    reservations = Reservation.objects.filter(
        statut='ACTIVE', date_expiration__lt=timezone.now()
    )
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