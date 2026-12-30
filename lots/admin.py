from django.contrib import admin

from .models import Ajustement, Lot


@admin.register(Lot)
class LotAdmin(admin.ModelAdmin):
    list_display = ('article', 'numero_lot', 'date_peremption', 'quantite')
    list_filter = ('date_peremption',)
    search_fields = ('numero_lot', 'article__reference', 'article__designation')


@admin.register(Ajustement)
class AjustementAdmin(admin.ModelAdmin):
    list_display = ('article', 'lot', 'type_ajustement', 'sens', 'quantite',
                    'statut', 'demandeur', 'decideur', 'date_demande')
    list_filter = ('statut', 'type_ajustement', 'sens')
    search_fields = ('article__reference', 'article__designation', 'motif', 'reference')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False