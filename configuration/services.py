from decimal import Decimal

from django.core.exceptions import ValidationError

from .models import Parametre


def get_parametre(code):
    """Retourne la valeur d'un paramètre, déjà convertie (bool ou Decimal)."""
    try:
        parametre = Parametre.objects.get(code=code)
    except Parametre.DoesNotExist:
        raise ValidationError(f"Paramètre inconnu : {code}")

    if parametre.type_valeur == 'bool':
        return parametre.valeur.strip().lower() in ('true', '1', 'oui')
    return Decimal(parametre.valeur)