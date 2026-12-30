from django.db.models import F, Q
from django.shortcuts import render

from articles.permissions import magasinier_requis

from . import services
from .models import Lot


@magasinier_requis
def lot_liste(request):
    q = request.GET.get('q', '').strip()
    lots = Lot.objects.select_related('article')
    if q:
        lots = lots.filter(
            Q(numero_lot__icontains=q)
            | Q(article__reference__icontains=q)
            | Q(article__designation__icontains=q))
    lots = list(lots.order_by(F('date_peremption').asc(nulls_last=True), 'numero_lot'))
    for lot in lots:
        lot.statut = services.statut_peremption(lot.date_peremption)
    return render(request, 'lots/liste.html', {'lots': lots, 'q': q})


@magasinier_requis
def alertes_peremption(request):
    lots = list(services.lots_bientot_perimes())
    for lot in lots:
        lot.statut = services.statut_peremption(lot.date_peremption)
    return render(request, 'lots/alertes.html',
                  {'lots': lots, 'jours': services.SEUIL_ALERTE_JOURS})