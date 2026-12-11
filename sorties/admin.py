from django.contrib import admin

from .models import Reservation


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'article',
        'quantite_demandee',
        'quantite_reservee',
        'statut',
        'date_expiration',
        'demandeur',
        'date_creation',
    )
    list_filter = ('statut', 'date_expiration')
    search_fields = ('besoin', 'demandeur__username')