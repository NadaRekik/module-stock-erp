from django import forms

from .models import Article


class ArticleForm(forms.ModelForm):
    class Meta:
        model = Article
        fields = ['reference', 'designation', 'categorie', 'unite', 'seuil_minimum']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for champ in self.fields.values():
            champ.widget.attrs['class'] = 'form-control'

    def clean_reference(self):
        reference = self.cleaned_data['reference'].upper()
        doublons = Article.objects.filter(reference__iexact=reference).exclude(pk=self.instance.pk)
        if doublons.exists():
            raise forms.ValidationError("Cette référence existe déjà.")
        return reference
