from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db import transaction
from django.forms import inlineformset_factory, modelformset_factory
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from articles.permissions import (
    est_magasinier, est_responsable, magasinier_requis, responsable_requis,
)

from . import services
from .forms import (
    ComptageForm, ControleForm, EcartForm, EmplacementForm, LigneForm, LotForm,
    RangementForm, ReceptionForm,
)
from .models import DerogationCapacite, LigneReception, MouvementStock, Reception

# statut -> (titre, formulaire de ligne, service appelé)
ETAPES = {
    'A_COMPTER': ("Compter la marchandise", ComptageForm, services.enregistrer_comptage),
    'A_CONTROLER': ("Contrôle qualité", ControleForm, services.enregistrer_controle),
    'A_LOTIR': ("Saisir les lots", LotForm, services.enregistrer_lots),
}


@login_required
def reception_liste(request):
    statut = request.GET.get('statut', '')
    receptions = Reception.objects.all()
    if statut:
        receptions = receptions.filter(statut=statut)
    return render(request, 'receptions/liste.html', {
        'receptions': receptions, 'statuts': Reception.STATUTS, 'statut_choisi': statut,
        'est_magasinier': est_magasinier(request.user),
    })


@magasinier_requis
def reception_creer(request):
    Lignes = inlineformset_factory(
        Reception, LigneReception, form=LigneForm, extra=4, min_num=1,
        validate_min=True, can_delete=False,
    )
    form = ReceptionForm(request.POST or None)
    lignes = Lignes(request.POST or None)
    if request.method == 'POST' and form.is_valid() and lignes.is_valid():
        with transaction.atomic():
            form.instance.magasinier = request.user
            lignes.instance = form.save()
            lignes.save()
        messages.success(request, "Livraison enregistrée.")
        return redirect('receptions:detail', pk=lignes.instance.pk)
    return render(request, 'receptions/creer.html', {'form': form, 'lignes': lignes})


@login_required
def reception_detail(request, pk):
    reception = get_object_or_404(Reception, pk=pk)
    return render(request, 'receptions/detail.html', {
        'reception': reception,
        'lignes': reception.lignes.select_related('article', 'emplacement'),
        'a_traiter': reception.statut in ETAPES or reception.statut == 'NON_CONFORME',
        'est_magasinier': est_magasinier(request.user),
    })


@magasinier_requis
def reception_etape(request, pk):
    """Affiche et enregistre l'étape qui correspond au statut actuel."""
    reception = get_object_or_404(Reception, pk=pk)
    if reception.statut == 'NON_CONFORME':
        return _declarer_ecart(request, reception)
    if reception.statut not in ETAPES:
        return redirect('receptions:detail', pk=pk)

    # Formulaire resté ouvert dans un autre onglet : ne pas l'appliquer à la mauvaise étape.
    if request.method == 'POST' and request.POST.get('etape') != reception.statut:
        messages.error(request, "Cette étape a déjà été traitée.")
        return redirect('receptions:detail', pk=pk)

    titre, formulaire, service = ETAPES[reception.statut]
    Lignes = modelformset_factory(LigneReception, form=formulaire, extra=0)
    lignes = Lignes(request.POST or None, queryset=reception.lignes.select_related('article'))
    erreurs = []
    if request.method == 'POST' and lignes.is_valid():
        try:
            service(reception, [f.instance for f in lignes.forms], request.user)
        except ValidationError as erreur:
            erreurs = erreur.messages
        else:
            messages.success(request, "Étape enregistrée.")
            return redirect('receptions:detail', pk=pk)
    return render(request, 'receptions/etape.html', {
        'reception': reception, 'titre': titre, 'lignes': lignes, 'erreurs': erreurs,
    })


def _declarer_ecart(request, reception):
    form = EcartForm(request.POST if 'motif' in request.POST else None)
    if form.is_bound and form.is_valid():
        try:
            services.declarer_ecart(reception, form.cleaned_data['motif'])
        except ValidationError as erreur:
            messages.error(request, " ".join(erreur.messages))
        else:
            messages.success(request, "Écart déclaré, fournisseur notifié.")
        return redirect('receptions:detail', pk=reception.pk)
    return render(request, 'receptions/ecart.html', {
        'reception': reception, 'form': form,
        'lignes': [ligne for ligne in reception.lignes.select_related('article') if not ligne.conforme],
    })


@login_required
def rangement_liste(request):
    lignes = LigneReception.objects.filter(
        reception__statut='RECUE', emplacement__isnull=True
    ).select_related('reception', 'article', 'lot')
    return render(request, 'receptions/rangement_liste.html', {
        'lignes': lignes,
        'derogations': DerogationCapacite.objects.filter(statut='EN_ATTENTE').select_related(
            'ligne__article', 'ligne__reception', 'emplacement', 'demandeur'),
        'est_magasinier': est_magasinier(request.user),
        'est_responsable': est_responsable(request.user),
    })


@magasinier_requis
def ranger_ligne(request, pk):
    ligne = get_object_or_404(LigneReception.objects.select_related('reception', 'article'), pk=pk)
    if ligne.reception.statut != 'RECUE' or ligne.emplacement_id or ligne.derogation_en_attente:
        messages.error(request, "Cette ligne n'est pas à ranger.")
        return redirect('receptions:rangement_liste')

    proposition = services.proposer_emplacement(ligne.article, ligne.quantite_recue)
    form = RangementForm(request.POST or None, initial={'emplacement': proposition})
    if request.method == 'POST' and form.is_valid():
        try:
            derogation = services.confirmer_emplacement(
                ligne, form.cleaned_data['emplacement'], request.user
            )
        except ValidationError as erreur:
            messages.error(request, " ".join(erreur.messages))
        else:
            if derogation:
                messages.warning(request, "Capacité dépassée : dérogation demandée au responsable.")
            else:
                messages.success(request, "Marchandise mise en stock.")
        return redirect('receptions:rangement_liste')
    return render(request, 'receptions/ranger.html', {
        'ligne': ligne, 'form': form, 'proposition': proposition,
        'emplacements': services.emplacements_avec_capacite(),
    })


@responsable_requis
@require_POST
def derogation_decider(request, pk):
    derogation = get_object_or_404(DerogationCapacite, pk=pk)
    decision = request.POST.get('decision')
    if decision not in ('accorder', 'refuser'):
        messages.error(request, "Décision inconnue.")
        return redirect('receptions:rangement_liste')
    try:
        services.decider_derogation(derogation, decision == 'accorder', request.user)
    except ValidationError as erreur:
        messages.error(request, " ".join(erreur.messages))
    else:
        messages.success(request, "Décision enregistrée.")
    return redirect('receptions:rangement_liste')


@login_required
def emplacement_liste(request):
    responsable = est_responsable(request.user)
    form = EmplacementForm(request.POST or None) if responsable else None
    if request.method == 'POST' and form is not None and form.is_valid():
        form.save()
        messages.success(request, "Emplacement ajouté.")
        return redirect('receptions:emplacement_liste')
    return render(request, 'receptions/emplacements.html', {
        'emplacements': services.emplacements_avec_capacite(), 'form': form,
    })


@login_required
def mouvement_liste(request):
    mouvements = MouvementStock.objects.select_related(
        'article', 'lot', 'emplacement', 'utilisateur')[:200]
    return render(request, 'receptions/mouvements.html', {'mouvements': mouvements})
