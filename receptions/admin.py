from django.contrib import admin

from .models import (
    DerogationCapacite, Emplacement, LigneReception, MouvementStock,
    Notification, Reception, StockEmplacement,
)


class LectureSeuleAdmin(admin.ModelAdmin):
    """Ces données sont écrites par les processus : consultation uniquement."""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class LigneInline(admin.TabularInline):
    model = LigneReception
    extra = 0


@admin.register(Reception)
class ReceptionAdmin(LectureSeuleAdmin):
    list_display = ('__str__', 'fournisseur', 'numero_commande', 'statut', 'date_creation')
    list_filter = ('statut',)
    search_fields = ('numero_bon', 'fournisseur', 'numero_commande')
    inlines = [LigneInline]


@admin.register(Emplacement)
class EmplacementAdmin(admin.ModelAdmin):
    list_display = ('code', 'description', 'capacite', 'actif')


@admin.register(StockEmplacement)
class StockEmplacementAdmin(LectureSeuleAdmin):
    list_display = ('emplacement', 'article', 'lot', 'quantite')


@admin.register(MouvementStock)
class MouvementStockAdmin(LectureSeuleAdmin):
    list_display = ('date', 'type_mouvement', 'article', 'lot', 'emplacement', 'quantite', 'reference')
    list_filter = ('type_mouvement',)


@admin.register(DerogationCapacite)
class DerogationAdmin(LectureSeuleAdmin):
    list_display = ('ligne', 'emplacement', 'statut', 'demandeur', 'decideur')


@admin.register(Notification)
class NotificationAdmin(LectureSeuleAdmin):
    list_display = ('destinataire', 'reception', 'message', 'date')
