from django.contrib import admin
from .models import Inventaire, LigneInventaire, Emplacement, Transfert, Seuil, DemandeAchat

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

    @admin.action(description="Créer les demandes d'achat")
    def creer_demandes(self, request, queryset):
        total = 0
        for seuil in queryset:
            stock = seuil.article.stock_actuel
            deja = DemandeAchat.objects.filter(article=seuil.article, traitee=False).exists()
            if stock < seuil.minimum and not deja:
                DemandeAchat.objects.create(article=seuil.article, quantite=seuil.quantite_a_commander)
                total += 1
        self.message_user(request, f"{total} demande(s) créée(s).")

admin.site.register([Emplacement, Transfert, DemandeAchat])