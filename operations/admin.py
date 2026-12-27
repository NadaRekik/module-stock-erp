from django.contrib import admin, messages
from django.core.exceptions import ValidationError

from articles.permissions import est_responsable

from . import services
from .models import (
    DemandeAchat, Historique, Inventaire, LigneInventaire, Seuil, Transfert,
)


def _appliquer(modeladmin, request, queryset, action, fonction, reserve=False):
    if reserve and not est_responsable(request.user):
        modeladmin.message_user(request, "Réservé au responsable.", messages.ERROR)
        return
    reussis = 0
    for objet in queryset:
        try:
            fonction(objet)
            Historique.tracer(request.user, objet, action)
            reussis += 1
        except ValidationError as erreur:
            modeladmin.message_user(
                request, f"{objet} : {' '.join(erreur.messages)}", messages.ERROR)
    if reussis:
        modeladmin.message_user(request, f"{reussis} élément(s) traité(s).")


class LigneInline(admin.TabularInline):
    model = LigneInventaire
    extra = 1
    readonly_fields = ("quantite_theorique", "ecart")

    def _ouvert(self, obj):
        return obj is None or obj.statut in Inventaire.SAISIE

    def has_add_permission(self, request, obj=None):
        return self._ouvert(obj)

    def has_change_permission(self, request, obj=None):
        return self._ouvert(obj)

    def has_delete_permission(self, request, obj=None):
        return obj is None or obj.statut == "EN_COURS"


@admin.register(Inventaire)
class InventaireAdmin(admin.ModelAdmin):
    list_display = ("id", "date", "statut")
    readonly_fields = ("statut",)
    inlines = [LigneInline]
    actions = ["generer", "terminer", "valider"]

    @admin.action(description="1. Générer la fiche de comptage")
    def generer(self, request, queryset):
        _appliquer(self, request, queryset, "Fiche générée.", services.generer_fiche)

    @admin.action(description="2. Terminer le comptage")
    def terminer(self, request, queryset):
        _appliquer(self, request, queryset, "Comptage terminé.", services.terminer_comptage)

    @admin.action(description="3. Valider les écarts (responsable)")
    def valider(self, request, queryset):
        _appliquer(self, request, queryset, "Écarts validés.", services.valider_ecarts, reserve=True)


@admin.register(Transfert)
class TransfertAdmin(admin.ModelAdmin):
    list_display = ("date", "article", "source", "destination", "quantite", "statut")
    actions = ["valider", "recevoir", "annuler"]

    def get_readonly_fields(self, request, obj=None):
        if obj is None:
            return ("statut", "quantite_recue")
        fixes = ("article", "lot", "source", "destination", "statut")
        if obj.statut == "A_VALIDER":
            return fixes + ("quantite_recue",)
        if obj.statut == "EN_TRANSIT":
            return fixes + ("quantite",)
        return fixes + ("quantite", "quantite_recue")

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.action(description="1. Valider et envoyer (responsable)")
    def valider(self, request, queryset):
        _appliquer(self, request, queryset, "Transfert envoyé : en transit.", services.valider_transfert, reserve=True)

    @admin.action(description="2. Confirmer la réception")
    def recevoir(self, request, queryset):
        _appliquer(self, request, queryset, "Réception confirmée.", services.recevoir_transfert)

    @admin.action(description="Annuler")
    def annuler(self, request, queryset):
        _appliquer(self, request, queryset, "Transfert annulé.", services.annuler_transfert)


@admin.register(Seuil)
class SeuilAdmin(admin.ModelAdmin):
    list_display = ("article", "minimum", "quantite_a_commander")
    actions = ["proposer"]

    @admin.display(description="Minimum")
    def minimum(self, seuil):
        return seuil.article.seuil_minimum

    @admin.action(description="Calculer les besoins")
    def proposer(self, request, queryset):
        total = sum(1 for s in queryset if services.proposer_reappro(s.article))
        self.message_user(request, f"{total} proposition(s) créée(s).")


@admin.register(DemandeAchat)
class DemandeAchatAdmin(admin.ModelAdmin):
    list_display = ("__str__", "quantite", "statut", "fournisseur",
                    "date_livraison_prevue", "date_relance")
    list_filter = ("statut",)
    actions = ["valider", "refuser", "relancer"]

    def get_readonly_fields(self, request, obj=None):
        if obj is None or obj.statut == "PROPOSEE":
            return ("statut", "date_relance")
        return ("article", "quantite", "statut", "fournisseur",
                "date_livraison_prevue", "date_relance")

    @admin.action(description="Valider et envoyer (responsable)")
    def valider(self, request, queryset):
        _appliquer(self, request, queryset, "Commande envoyée au fournisseur.",
                   lambda d: services.decider_proposition(d, True), reserve=True)

    @admin.action(description="Refuser (responsable)")
    def refuser(self, request, queryset):
        _appliquer(self, request, queryset, "Proposition refusée.",
                   lambda d: services.decider_proposition(d, False), reserve=True)

    @admin.action(description="Relancer le fournisseur")
    def relancer(self, request, queryset):
        _appliquer(self, request, queryset, "Fournisseur relancé.", services.relancer)
