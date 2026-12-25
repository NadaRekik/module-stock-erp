from django.contrib import admin

from .models import Reservation, Retour, Sortie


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

@admin.register(Sortie)
class SortieAdmin(admin.ModelAdmin):
    list_display = ('id', 'article', 'quantite', 'statut', 'demandeur', 'date_creation')
    list_filter = ('statut',)
    readonly_fields = ('statut',)


@admin.register(Retour)
class RetourAdmin(admin.ModelAdmin):
    list_display = ('id', 'sortie', 'quantite', 'statut', 'demandeur', 'date_creation')
    list_filter = ('statut',)
    readonly_fields = ('statut',)
