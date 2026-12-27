from django import forms

from .models import DemandeAchat, Inventaire, LigneInventaire, Seuil, Transfert


class Bootstrap:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for champ in self.fields.values():
            liste = isinstance(champ.widget, forms.Select)
            champ.widget.attrs["class"] = "form-select" if liste else "form-control"


class LigneForm(Bootstrap, forms.ModelForm):
    class Meta:
        model = LigneInventaire
        fields = ["article", "emplacement", "quantite_comptee"]


LignesFormSet = forms.inlineformset_factory(
    Inventaire, LigneInventaire, form=LigneForm, extra=1, can_delete=False)


class TransfertForm(Bootstrap, forms.ModelForm):
    class Meta:
        model = Transfert
        fields = ["article", "lot", "source", "destination", "quantite"]


class QuantiteForm(Bootstrap, forms.ModelForm):
    class Meta:
        model = Transfert
        fields = ["quantite"]


class ReceptionForm(Bootstrap, forms.ModelForm):
    class Meta:
        model = Transfert
        fields = ["quantite_recue"]
        labels = {"quantite_recue": "Quantité reçue"}


class SeuilForm(Bootstrap, forms.ModelForm):
    class Meta:
        model = Seuil
        fields = ["article", "quantite_a_commander"]
        labels = {"quantite_a_commander": "Quantité à commander"}


class DemandeForm(Bootstrap, forms.ModelForm):
    class Meta:
        model = DemandeAchat
        fields = ["quantite", "fournisseur", "date_livraison_prevue"]
        labels = {"quantite": "Quantité",
                  "date_livraison_prevue": "Livraison prévue"}
        widgets = {"date_livraison_prevue": forms.DateInput(
            attrs={"type": "date"}, format="%Y-%m-%d")}
