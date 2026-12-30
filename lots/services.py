from datetime import date, timedelta

from .models import Lot

SEUIL_ALERTE_JOURS = 30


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