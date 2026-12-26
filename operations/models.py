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