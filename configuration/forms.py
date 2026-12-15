from decimal import Decimal, InvalidOperation

from django import forms

from .models import Parametre


class ParametreForm(forms.ModelForm):
    class Meta:
        model = Parametre
        fields = ['valeur']

    def clean_valeur(self):
        valeur = self.cleaned_data['valeur'].strip().lower()
        if self.instance.type_valeur == 'bool':
            if valeur not in ('true', 'false'):
                raise forms.ValidationError("La valeur doit être true ou false.")
            return valeur
        try:
            nombre = Decimal(valeur)
        except InvalidOperation:
            raise forms.ValidationError("La valeur doit être un nombre.")
        if nombre < 0:
            raise forms.ValidationError("Le seuil doit être positif.")
        return valeur