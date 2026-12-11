from django import forms

from .models import Reservation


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