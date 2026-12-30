from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from importlib import import_module
from importlib.util import find_spec

from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from articles.models import Article
from configuration.services import get_parametre

from .models import Ajustement, Lot

SEUIL_ALERTE_JOURS = 30


# --- Péremption -------------------------------------------------------------

def statut_peremption(date_peremption, jours=SEUIL_ALERTE_JOURS):
    """Retourne 'sans_date', 'perime', 'bientot' ou 'ok'."""
    if date_peremption is None:
        return 'sans_date'
    aujourdhui = date.today()
    if date_peremption < aujourdhui:
        return 'perime'
    if date_peremption <= aujourdhui + timedelta(days=jours):
        return 'bientot'
    return 'ok'


def lots_bientot_perimes(jours=SEUIL_ALERTE_JOURS):
    """Lots encore en stock dont la péremption est dépassée ou proche."""
    limite = date.today() + timedelta(days=jours)
    return (Lot.objects.select_related('article')
            .filter(date_peremption__isnull=False,
                    date_peremption__lte=limite,
                    quantite__gt=0)
            .order_by('date_peremption'))


# --- Accès au stock ---------------------------------------------------------
# Si stock/services.py (Salma) fournit entrer() ou sortir(), on l'utilise.
# Sinon, calcul provisoire sur Article.stock_actuel (comme sorties/stock_gateway.py).

def _fonction_stock(nom):
    if find_spec('stock.services') is None:
        return None
    return getattr(import_module('stock.services'), nom, None)


def _retirer_du_stock(article, quantite):
    fonction = _fonction_stock('sortir')
    if fonction:
        fonction(article, quantite)
        return
    modifies = Article.objects.filter(
        pk=article.pk, stock_actuel__gte=quantite
    ).update(stock_actuel=F('stock_actuel') - quantite)
    if not modifies:
        raise ValidationError("Stock insuffisant pour cet ajustement.")


def _ajouter_au_stock(article, quantite):
    fonction = _fonction_stock('entrer')
    if fonction:
        fonction(article, quantite)
        return
    Article.objects.filter(pk=article.pk).update(
        stock_actuel=F('stock_actuel') + quantite)


# --- Ajustement, casse, rebut -----------------------------------------------

def _en_decimal(quantite):
    try:
        quantite = Decimal(str(quantite))
    except InvalidOperation:
        raise ValidationError("La quantité doit être un nombre.")
    if quantite <= 0:
        raise ValidationError("La quantité doit être strictement positive.")
    return quantite


def _appliquer(ajustement):
    """Modifie le stock de l'article et du lot. À appeler dans une transaction."""
    article, quantite = ajustement.article, ajustement.quantite
    lot = None
    if ajustement.lot_id:
        lot = Lot.objects.select_for_update().get(pk=ajustement.lot_id)

    if ajustement.sens == 'MOINS':
        if lot and lot.quantite < quantite:
            raise ValidationError(
                f"Le lot {lot.numero_lot} ne contient que {lot.quantite}.")
        _retirer_du_stock(article, quantite)
        if lot:
            Lot.objects.filter(pk=lot.pk).update(quantite=F('quantite') - quantite)
    else:
        _ajouter_au_stock(article, quantite)
        if lot:
            Lot.objects.filter(pk=lot.pk).update(quantite=F('quantite') + quantite)


def _marquer_decision(ajustement, statut, utilisateur):
    ajustement.statut = statut
    ajustement.decideur = utilisateur
    ajustement.date_decision = timezone.now()
    ajustement.save(update_fields=['statut', 'decideur', 'date_decision'])


def creer_ajustement(article, quantite, sens, type_ajustement, motif, utilisateur,
                     lot=None, reference=''):
    """Crée un ajustement. Au-delà du seuil, il attend la validation d'un administrateur.

    Sinon il est validé tout de suite et le stock est mis à jour.
    """
    quantite = _en_decimal(quantite)
    motif = (motif or '').strip()
    if not motif:
        raise ValidationError("Le motif est obligatoire.")
    if sens not in ('PLUS', 'MOINS'):
        raise ValidationError("Le sens de l'ajustement est invalide.")
    if type_ajustement not in ('CASSE', 'REBUT', 'ECART'):
        raise ValidationError("Le type d'ajustement est invalide.")
    if type_ajustement in ('CASSE', 'REBUT') and sens != 'MOINS':
        raise ValidationError("Une casse ou un rebut retire du stock.")
    if lot is not None and lot.article_id != article.pk:
        raise ValidationError(f"Le lot {lot.numero_lot} n'appartient pas à cet article.")

    seuil = get_parametre('AJUSTEMENT_SEUIL_VALIDATION')

    with transaction.atomic():
        ajustement = Ajustement.objects.create(
            article=article, lot=lot, type_ajustement=type_ajustement, sens=sens,
            quantite=quantite, motif=motif, reference=reference.strip(),
            demandeur=utilisateur)
        if quantite <= seuil:
            _appliquer(ajustement)
            _marquer_decision(ajustement, 'VALIDE', utilisateur)
    return ajustement


def decider_ajustement(ajustement, acceptee, utilisateur):
    """Validation ou refus par un administrateur (le droit est contrôlé dans la vue)."""
    with transaction.atomic():
        ajustement = Ajustement.objects.select_for_update().get(pk=ajustement.pk)
        if ajustement.statut != 'EN_ATTENTE':
            raise ValidationError("Cet ajustement a déjà été traité.")
        if acceptee:
            _appliquer(ajustement)
            _marquer_decision(ajustement, 'VALIDE', utilisateur)
        else:
            _marquer_decision(ajustement, 'REFUSE', utilisateur)
    return ajustement