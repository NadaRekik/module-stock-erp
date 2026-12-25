from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from . import services
from .forms import ReservationForm, RetourForm, SortieForm
from .models import Reservation, Retour, Sortie


@login_required
def reservation_liste(request):
    services.expirer_reservations()  # met à jour les réservations expirées
    statut = request.GET.get('statut') or None
    reservations = services.lister_reservations(statut)
    return render(request, 'sorties/reservation_liste.html', {
        'reservations': reservations,
        'statuts': Reservation.STATUTS,
        'statut_choisi': statut,
    })


@login_required
def reservation_creer(request):
    form = ReservationForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        donnees = form.cleaned_data
        try:
            services.creer_reservation(
                article=donnees['article'],
                quantite=donnees['quantite_demandee'],
                demandeur=request.user,
                date_expiration=donnees['date_expiration'],
                partielle_autorisee=donnees['reservation_partielle_autorisee'],
                besoin=donnees['besoin'],
            )
        except ValidationError as erreur:
            form.add_error(None, erreur.messages)
        else:
            messages.success(request, "Réservation créée.")
            return redirect('sorties:reservation_liste')
    return render(request, 'sorties/reservation_form.html', {'form': form})


@login_required
@require_POST
def reservation_annuler(request, pk):
    reservation = get_object_or_404(Reservation, pk=pk)
    try:
        services.annuler_reservation(reservation)
    except ValidationError as erreur:
        messages.error(request, " ".join(erreur.messages))
    else:
        messages.success(request, "Réservation annulée.")
    return redirect('sorties:reservation_liste')

def _role(*groupes):
    return user_passes_test(
        lambda u: u.is_superuser or u.groups.filter(name__in=groupes).exists())


admin_requis = _role('Administrateur')
magasinier_requis = _role('Administrateur', 'Magasinier')


def _executer(request, action, succes, retour_vers):
    try:
        action()
    except ValidationError as erreur:
        messages.error(request, " ".join(erreur.messages))
    else:
        messages.success(request, succes)
    return redirect(retour_vers)


@login_required
def sortie_liste(request):
    sorties = Sortie.objects.select_related('article', 'demandeur')
    return render(request, 'sorties/sortie_liste.html', {'sorties': sorties})


@login_required
def sortie_creer(request):
    form = SortieForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            services.creer_sortie(demandeur=request.user, **form.cleaned_data)
        except ValidationError as erreur:
            form.add_error(None, erreur.messages)
        else:
            messages.success(request, "Demande de sortie enregistrée.")
            return redirect('sorties:sortie_liste')
    return render(request, 'sorties/formulaire.html',
                  {'form': form, 'titre': "Nouvelle sortie"})


@login_required
@admin_requis
@require_POST
def sortie_valider(request, pk, decision):
    sortie = get_object_or_404(Sortie, pk=pk)
    return _executer(
        request,
        lambda: services.valider_sortie(sortie, request.user, decision == 'approuver'),
        "Décision enregistrée.", 'sorties:sortie_liste')


@login_required
@magasinier_requis
@require_POST
def sortie_confirmer(request, pk):
    sortie = get_object_or_404(Sortie, pk=pk)
    return _executer(request, lambda: services.confirmer_sortie(sortie),
                     "Sortie confirmée, stock mis à jour.", 'sorties:sortie_liste')


@login_required
def sortie_bon(request, pk):
    sortie = get_object_or_404(Sortie, pk=pk, statut__in=['APPROUVEE', 'CONFIRMEE'])
    return render(request, 'sorties/sortie_bon.html', {'sortie': sortie})


@login_required
def retour_liste(request):
    retours = Retour.objects.select_related('sortie__article', 'demandeur')
    return render(request, 'sorties/retour_liste.html', {'retours': retours})


@login_required
def retour_creer(request):
    form = RetourForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            services.creer_retour(demandeur=request.user, **form.cleaned_data)
        except ValidationError as erreur:
            form.add_error(None, erreur.messages)
        else:
            messages.success(request, "Demande de retour enregistrée.")
            return redirect('sorties:retour_liste')
    return render(request, 'sorties/formulaire.html',
                  {'form': form, 'titre': "Nouveau retour"})


@login_required
@magasinier_requis
@require_POST
def retour_decider(request, pk, decision):
    retour = get_object_or_404(Retour, pk=pk)
    return _executer(
        request, lambda: services.decider_retour(retour, decision == 'accepter'),
        "Décision enregistrée.", 'sorties:retour_liste')


@login_required
@magasinier_requis
@require_POST
def retour_controler(request, pk, etat):
    retour = get_object_or_404(Retour, pk=pk)
    return _executer(
        request, lambda: services.controler_retour(retour, etat == 'bon'),
        "Contrôle enregistré.", 'sorties:retour_liste')
