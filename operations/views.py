from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from articles.permissions import est_responsable, magasinier_requis

from . import services
from .forms import (
    DemandeForm, LignesFormSet, QuantiteForm, ReceptionForm, SeuilForm, TransfertForm,
)
from .models import DemandeAchat, Inventaire, Seuil, Transfert


def _exiger_responsable(request):
    if not est_responsable(request.user):
        raise PermissionDenied


def _executer(request, fonction, message):
    """Exécute une règle métier ; en cas de refus, rien n'est enregistré."""
    try:
        with transaction.atomic():
            fonction()
    except ValidationError as erreur:
        messages.error(request, " ".join(erreur.messages))
        return False
    messages.success(request, message)
    return True


# ---------------------------------------------------------------- Inventaire

@magasinier_requis
def inventaire_liste(request):
    if request.method == "POST":
        inventaire = Inventaire.objects.create()
        return redirect("operations:inventaire", pk=inventaire.pk)
    return render(request, "operations/inventaire_liste.html", {
        "inventaires": Inventaire.objects.order_by("-pk")})


@magasinier_requis
def inventaire_detail(request, pk):
    inventaire = get_object_or_404(Inventaire, pk=pk)
    saisie = inventaire.statut in Inventaire.SAISIE
    action = request.POST.get("action")
    formset = LignesFormSet(
        request.POST if action in ("enregistrer", "terminer") else None, instance=inventaire)

    if action == "generer":
        _executer(request, lambda: services.generer_fiche(inventaire), "Fiche générée.")
        return redirect("operations:inventaire", pk=pk)
    if action == "valider":
        _exiger_responsable(request)
        _executer(request, lambda: services.valider_ecarts(inventaire), "Écarts validés.")
        return redirect("operations:inventaire", pk=pk)
    if action in ("enregistrer", "terminer") and saisie and formset.is_valid():
        formset.save()
        if action == "terminer":
            _executer(request, lambda: services.terminer_comptage(inventaire),
                      "Comptage terminé.")
        else:
            messages.success(request, "Comptage enregistré.")
        return redirect("operations:inventaire", pk=pk)

    return render(request, "operations/inventaire_detail.html", {
        "inventaire": inventaire, "formset": formset, "saisie": saisie,
        "lignes": inventaire.lignes.select_related("article", "emplacement"),
        "est_responsable": est_responsable(request.user),
    })


# ---------------------------------------------------------------- Transfert

@magasinier_requis
def transfert_liste(request):
    return render(request, "operations/transfert_liste.html", {
        "transferts": Transfert.objects.select_related(
            "article", "source", "destination").order_by("-pk")})


@magasinier_requis
def transfert_creer(request):
    form = TransfertForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        transfert = form.save()
        messages.success(request, "Ordre de transfert créé.")
        return redirect("operations:transfert", pk=transfert.pk)
    return render(request, "operations/formulaire.html", {
        "form": form, "titre": "Nouveau transfert"})


@magasinier_requis
def transfert_detail(request, pk):
    transfert = get_object_or_404(Transfert, pk=pk)
    action = request.POST.get("action")
    if action == "valider" and transfert.statut == "A_VALIDER":
        _exiger_responsable(request)
        form = QuantiteForm(request.POST, instance=transfert)
        if form.is_valid():
            def valider():
                form.save()
                services.valider_transfert(transfert)
            _executer(request, valider, "Transfert envoyé : en transit.")
        else:
            messages.error(request, "Quantité invalide.")
    elif action == "recevoir" and transfert.statut == "EN_TRANSIT":
        form = ReceptionForm(request.POST, instance=transfert)
        if form.is_valid():
            def recevoir():
                form.save()
                services.recevoir_transfert(transfert)
            _executer(request, recevoir, "Réception confirmée.")
        else:
            messages.error(request, "Quantité invalide.")
    elif action == "annuler":
        _executer(request, lambda: services.annuler_transfert(transfert), "Transfert annulé.")
    if request.method == "POST":
        return redirect("operations:transfert", pk=pk)
    return render(request, "operations/transfert_detail.html", {
        "transfert": transfert,
        "quantite_form": QuantiteForm(instance=transfert),
        "reception_form": ReceptionForm(instance=transfert),
        "est_responsable": est_responsable(request.user),
    })


# ---------------------------------------------------------------- Réapprovisionnement

@magasinier_requis
def reappro_liste(request):
    action = request.POST.get("action")
    form = SeuilForm(request.POST if action == "seuil" else None)
    if action == "calculer":
        total = sum(1 for s in Seuil.objects.select_related("article")
                    if services.proposer_reappro(s.article))
        messages.success(request, f"{total} proposition(s) créée(s).")
        return redirect("operations:reappro")
    if action == "seuil" and form.is_valid():
        _exiger_responsable(request)
        form.save()
        messages.success(request, "Seuil enregistré.")
        return redirect("operations:reappro")
    return render(request, "operations/reappro_liste.html", {
        "demandes": DemandeAchat.objects.select_related("article").order_by("-pk"),
        "seuils": Seuil.objects.select_related("article"),
        "form": form,
        "est_responsable": est_responsable(request.user),
    })


@magasinier_requis
def demande_detail(request, pk):
    demande = get_object_or_404(DemandeAchat, pk=pk)
    action = request.POST.get("action")
    form = DemandeForm(request.POST if action == "valider" else None, instance=demande)
    if action in ("valider", "refuser", "relancer"):
        _exiger_responsable(request)
        if action == "relancer":
            _executer(request, lambda: services.relancer(demande), "Fournisseur relancé.")
        elif action == "refuser":
            _executer(request, lambda: services.decider_proposition(demande, False),
                      "Proposition refusée.")
        elif demande.statut == "PROPOSEE" and form.is_valid():
            def valider():
                form.save()
                services.decider_proposition(demande, True)
            _executer(request, valider, "Commande envoyée au fournisseur.")
        else:
            messages.error(request, "Vérifiez les champs saisis.")
        return redirect("operations:demande", pk=pk)
    return render(request, "operations/demande_detail.html", {
        "demande": demande, "form": form,
        "est_responsable": est_responsable(request.user),
    })
