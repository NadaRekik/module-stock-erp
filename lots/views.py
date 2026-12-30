from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import F, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from articles.permissions import est_responsable, magasinier_requis, responsable_requis

from . import services
from .forms import AjustementForm
from .models import Ajustement, Lot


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


@magasinier_requis
def ajustement_liste(request):
    ajustements = Ajustement.objects.select_related(
        'article', 'lot', 'demandeur', 'decideur')
    return render(request, 'lots/ajustement_liste.html', {
        'ajustements': ajustements,
        'peut_valider': est_responsable(request.user),
    })


@magasinier_requis
def ajustement_creer(request):
    form = AjustementForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            ajustement = services.creer_ajustement(
                utilisateur=request.user, **form.cleaned_data)
        except ValidationError as erreur:
            form.add_error(None, erreur)
        else:
            if ajustement.statut == 'EN_ATTENTE':
                messages.warning(
                    request, "Ajustement enregistré : en attente de validation par un administrateur.")
            else:
                messages.success(request, "Ajustement validé et stock mis à jour.")
            return redirect('lots:ajustements')
    return render(request, 'lots/ajustement_formulaire.html', {'form': form})


@responsable_requis
@require_POST
def ajustement_decider(request, pk):
    ajustement = get_object_or_404(Ajustement, pk=pk)
    acceptee = request.POST.get('decision') == 'valider'
    try:
        services.decider_ajustement(ajustement, acceptee, request.user)
    except ValidationError as erreur:
        messages.error(request, ' '.join(erreur.messages))
    else:
        messages.success(
            request, "Ajustement validé." if acceptee else "Ajustement refusé.")
    return redirect('lots:ajustements')