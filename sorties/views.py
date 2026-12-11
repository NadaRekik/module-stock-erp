from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from . import services
from .forms import ReservationForm
from .models import Reservation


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