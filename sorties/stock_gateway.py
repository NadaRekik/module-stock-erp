"""Point d'accès unique au stock.

Si stock/services.py (partie de Salma) fournit la fonction, on l'utilise.
Sinon, un calcul provisoire basé sur Article.stock_actuel prend le relais.
"""
from decimal import Decimal
from importlib import import_module
from importlib.util import find_spec

from django.core.exceptions import ValidationError
from django.db.models import F, Sum

from articles.models import Article

from .models import Reservation


def _fonction(nom):
    if find_spec('stock.services') is None:
        return None
    return getattr(import_module('stock.services'), nom, None)


def verifier_quantite(quantite):
    quantite = Decimal(quantite)
    if quantite <= 0:
        raise ValidationError("La quantité doit être strictement positive.")
    # Article.stock_actuel est un entier.
    if quantite != quantite.to_integral_value():
        raise ValidationError("La quantité doit être un nombre entier.")
    return quantite


def quantite_disponible(article):
    fonction = _fonction('quantite_disponible')
    if fonction:
        return fonction(article)
    stock = Article.objects.get(pk=article.pk).stock_actuel
    reserve = Reservation.objects.filter(article=article, statut='ACTIVE').aggregate(
        total=Sum('quantite_reservee'))['total'] or Decimal('0')
    return Decimal(stock) - reserve


def reserver(article, quantite):
    fonction = _fonction('reserver')
    if fonction:
        fonction(article, quantite)
    # Sinon rien à faire : les réservations actives sont déjà déduites.


def liberer(article, quantite):
    fonction = _fonction('liberer')
    if fonction:
        fonction(article, quantite)


def sortir(article, quantite):
    fonction = _fonction('sortir')
    if fonction:
        return fonction(article, quantite)
    modifies = Article.objects.filter(pk=article.pk, stock_actuel__gte=int(quantite)).update(
        stock_actuel=F('stock_actuel') - int(quantite))
    if not modifies:
        raise ValidationError("Stock physique insuffisant.")


def entrer(article, quantite):
    fonction = _fonction('entrer')
    if fonction:
        return fonction(article, quantite)
    Article.objects.filter(pk=article.pk).update(
        stock_actuel=F('stock_actuel') + int(quantite))
