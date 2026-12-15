from django.db import models


class Parametre(models.Model):
    TYPES = [
        ('bool', 'Booléen'),
        ('decimal', 'Nombre décimal'),
    ]

    code = models.CharField(max_length=50, unique=True)
    valeur = models.CharField(max_length=100)
    type_valeur = models.CharField(max_length=10, choices=TYPES)
    description = models.CharField(max_length=255, blank=True)

    def __str__(self):
        return f"{self.code} = {self.valeur}"

    class Meta:
        verbose_name = "Paramètre"
        verbose_name_plural = "Paramètres"