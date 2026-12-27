from django import forms

from .models import Emplacement, LigneReception, Reception


class StyleBootstrap:
    """Ajoute les classes Bootstrap aux champs."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for champ in self.fields.values():
            case = isinstance(champ.widget, forms.CheckboxInput)
            champ.widget.attrs['class'] = 'form-check-input' if case else 'form-control'


class ReceptionForm(StyleBootstrap, forms.ModelForm):
    class Meta:
        model = Reception
        fields = ['fournisseur', 'numero_commande', 'numero_avis']


class LigneForm(StyleBootstrap, forms.ModelForm):
    class Meta:
        model = LigneReception
        fields = ['article', 'quantite_commandee', 'quantite_annoncee']

    def clean_quantite_commandee(self):
        quantite = self.cleaned_data['quantite_commandee']
        if quantite <= 0:
            raise forms.ValidationError("La quantité doit être strictement positive.")
        return quantite


class ComptageForm(StyleBootstrap, forms.ModelForm):
    class Meta:
        model = LigneReception
        fields = ['quantite_recue', 'etat']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['quantite_recue'].required = True


class ControleForm(StyleBootstrap, forms.ModelForm):
    qualite_conforme = forms.TypedChoiceField(
        label="Qualité conforme",
        choices=[('', '---------'), ('oui', 'Oui'), ('non', 'Non')],
        coerce=lambda valeur: valeur == 'oui',
    )

    class Meta:
        model = LigneReception
        fields = ['qualite_conforme', 'commentaire_qualite']


class LotForm(StyleBootstrap, forms.ModelForm):
    class Meta:
        model = LigneReception
        fields = ['numero_lot', 'date_peremption']
        widgets = {'date_peremption': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d')}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['numero_lot'].required = True


class EcartForm(StyleBootstrap, forms.Form):
    motif = forms.CharField(label="Description de l'écart", widget=forms.Textarea(attrs={'rows': 4}))


class EmplacementForm(StyleBootstrap, forms.ModelForm):
    class Meta:
        model = Emplacement
        fields = ['code', 'description', 'capacite', 'actif']


class RangementForm(StyleBootstrap, forms.Form):
    emplacement = forms.ModelChoiceField(
        label="Emplacement confirmé", queryset=Emplacement.objects.filter(actif=True)
    )
