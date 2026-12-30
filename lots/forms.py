from decimal import Decimal

from django import forms

from articles.models import Article

from .models import Ajustement, Lot


class AjustementForm(forms.Form):
    article = forms.ModelChoiceField(queryset=Article.objects.all(), label="Article")
    lot = forms.ModelChoiceField(
        queryset=Lot.objects.select_related('article'), required=False,
        label="Lot (facultatif)")
    type_ajustement = forms.ChoiceField(choices=Ajustement.TYPES, label="Type")
    sens = forms.ChoiceField(choices=Ajustement.SENS, label="Sens")
    quantite = forms.DecimalField(
        max_digits=12, decimal_places=3, min_value=Decimal('0.001'), label="Quantité")
    motif = forms.CharField(widget=forms.Textarea(attrs={'rows': 3}), label="Motif")
    reference = forms.CharField(
        max_length=50, required=False, label="Document d'origine (facultatif)")