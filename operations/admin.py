from django.contrib import admin
from .models import Inventaire, LigneInventaire, Seuil, DemandeAchat, Transfert

class LigneInline(admin.TabularInline):
    model = LigneInventaire
    readonly_fields = ("quantite_theorique", "ecart")

    def has_add_permission(self, request, obj=None):
        return not (obj and obj.valide)

    def has_change_permission(self, request, obj=None):
        return not (obj and obj.valide)

    def has_delete_permission(self, request, obj=None):
        return not (obj and obj.valide)

@admin.register(Inventaire)
class InventaireAdmin(admin.ModelAdmin):
    list_display = ("id", "date", "valide")
    inlines = [LigneInline]

    def get_readonly_fields(self, request, obj=None):
        return ("valide",) if obj and obj.valide else ()

@admin.register(Seuil)
class SeuilAdmin(admin.ModelAdmin):
    list_display = ("article", "minimum", "quantite_a_commander")
    actions = ["creer_demandes"]

    @admin.display(description="Minimum")
    def minimum(self, seuil):
        return seuil.article.seuil_minimum

    @admin.action(description="Créer les demandes d'achat")
    def creer_demandes(self, request, queryset):
        total = 0
        for seuil in queryset:
            deja = DemandeAchat.objects.filter(article=seuil.article, traitee=False).exists()
            if seuil.article.seuil_atteint and not deja:
                DemandeAchat.objects.create(article=seuil.article, quantite=seuil.quantite_a_commander)
                total += 1
        self.message_user(request, f"{total} demande(s) créée(s).")

admin.site.register(DemandeAchat)


@admin.register(Transfert)
class TransfertAdmin(admin.ModelAdmin):
    list_display = ("date", "article", "source", "destination", "quantite")

    # Un transfert enregistré ne se modifie pas et ne se supprime pas.
    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
