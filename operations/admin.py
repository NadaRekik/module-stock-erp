from django.contrib import admin
from .models import Inventaire, LigneInventaire

class LigneInline(admin.TabularInline):
    model = LigneInventaire
    readonly_fields = ("quantite_theorique", "ecart")

@admin.register(Inventaire)
class InventaireAdmin(admin.ModelAdmin):
    list_display = ("id", "date", "valide")
    inlines = [LigneInline]