from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from articles.models import Article

class Inventaire(models.Model):
    date = models.DateField(auto_now_add=True)
    valide = models.BooleanField(default=False)

    def __str__(self):
        return f"Inventaire {self.pk}"

class LigneInventaire(models.Model):
    inventaire = models.ForeignKey(Inventaire, on_delete=models.CASCADE, related_name="lignes")
    article = models.ForeignKey(Article, on_delete=models.PROTECT)
    quantite_theorique = models.IntegerField(editable=False)
    quantite_comptee = models.PositiveIntegerField()

    def save(self, *args, **kwargs):
        if self.quantite_theorique is None:
            self.quantite_theorique = self.article.stock_actuel
        super().save(*args, **kwargs)

    def ecart(self):
        if self.quantite_theorique is None:
            return None
        return self.quantite_comptee - self.quantite_theorique

class Emplacement(models.Model):
    nom = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.nom

class Transfert(models.Model):
    date = models.DateField(auto_now_add=True)
    article = models.ForeignKey(Article, on_delete=models.PROTECT)
    source = models.ForeignKey(Emplacement, on_delete=models.PROTECT, related_name="departs")
    destination = models.ForeignKey(Emplacement, on_delete=models.PROTECT, related_name="arrivees")
    quantite = models.PositiveIntegerField(validators=[MinValueValidator(1)])

    def clean(self):
        if self.source_id and self.source_id == self.destination_id:
            raise ValidationError("La source et la destination doivent être différentes.")

class Seuil(models.Model):
    article = models.OneToOneField(Article, on_delete=models.CASCADE)
    minimum = models.PositiveIntegerField()
    quantite_a_commander = models.PositiveIntegerField(validators=[MinValueValidator(1)])

    def __str__(self):
        return f"Seuil {self.article}"

class DemandeAchat(models.Model):
    date = models.DateField(auto_now_add=True)
    article = models.ForeignKey(Article, on_delete=models.PROTECT)
    quantite = models.PositiveIntegerField()
    traitee = models.BooleanField(default=False)