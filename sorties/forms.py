from django import forms

from .models import Reservation, Retour, Sortie


class ReservationForm(forms.ModelForm):
    class Meta:
        model = Reservation
        fields = [
            'article',
            'quantite_demandee',
            'reservation_partielle_autorisee',
            'besoin',
            'date_expiration',
        ]
        widgets = {
            'date_expiration': forms.DateTimeInput(
                attrs={'type': 'datetime-local'}, format='%Y-%m-%dT%H:%M'
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['date_expiration'].input_formats = ['%Y-%m-%dT%H:%M']
        for nom, champ in self.fields.items():
            if nom == 'reservation_partielle_autorisee':
                champ.widget.attrs['class'] = 'form-check-input'
            else:
                champ.widget.attrs['class'] = 'form-control'

class _Bootstrap(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for champ in self.fields.values():
            champ.widget.attrs['class'] = 'form-control'


class SortieForm(_Bootstrap):
    class Meta:
        model = Sortie
        fields = ['article', 'quantite', 'reservation', 'motif']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['reservation'].queryset = Reservation.objects.filter(statut='ACTIVE')


class RetourForm(_Bootstrap):
    class Meta:
        model = Retour
        fields = ['sortie', 'quantite', 'motif']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['sortie'].queryset = Sortie.objects.filter(statut='CONFIRMEE')
