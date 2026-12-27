from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models, transaction
from django.db.models import F, Sum
from articles.models import Article
from receptions.models import Emplacement, StockEmplacement


def quantite(**options):
    return models.DecimalField(max_digits=12, decimal_places=3, **options)

class Inventaire(models.Model):
    date = models.DateField(auto_now_add=True)
    valide = models.BooleanField(default=False)

    def __str__(self):
        return f"Inventaire {self.pk}"

class LigneInventaire(models.Model):
    inventaire = models.ForeignKey(Inventaire, on_delete=models.CASCADE, related_name="lignes")
    article = models.ForeignKey(Article, on_delete=models.PROTECT)
    quantite_theorique = quantite(editable=False)
    quantite_comptee = quantite(validators=[MinValueValidator(0)])

    def save(self, *args, **kwargs):
        if self.quantite_theorique is None:
            self.quantite_theorique = self.article.stock_actuel
        super().save(*args, **kwargs)

    def ecart(self):
        if self.quantite_theorique is None:
            return None
        return self.quantite_comptee - self.quantite_theorique

class Seuil(models.Model):
    # Le minimum est celui de la fiche article (seuil_minimum).
    article = models.OneToOneField(Article, on_delete=models.CASCADE)
    quantite_a_commander = quantite(validators=[MinValueValidator(Decimal("0.001"))])

    def __str__(self):
        return f"Seuil {self.article}"

class DemandeAchat(models.Model):
    date = models.DateField(auto_now_add=True)
    article = models.ForeignKey(Article, on_delete=models.PROTECT)
    quantite = quantite()
    traitee = models.BooleanField(default=False)


class Transfert(models.Model):
    date = models.DateField(auto_now_add=True)
    article = models.ForeignKey(Article, on_delete=models.PROTECT)
    lot = models.ForeignKey("lots.Lot", on_delete=models.PROTECT, null=True, blank=True)
    source = models.ForeignKey(
        "receptions.Emplacement", on_delete=models.PROTECT, related_name="departs")
    destination = models.ForeignKey(
        "receptions.Emplacement", on_delete=models.PROTECT, related_name="arrivees")
    quantite = quantite(validators=[MinValueValidator(Decimal("0.001"))])

    def __str__(self):
        return f"Transfert {self.article.reference} : {self.source} vers {self.destination}"

    def clean(self):
        if not (self.article_id and self.source_id and self.destination_id and self.quantite):
            return
        if self.source_id == self.destination_id:
            raise ValidationError("La source et la destination doivent être différentes.")
        if self.lot_id and self.lot.article_id != self.article_id:
            raise ValidationError("Ce lot n'appartient pas à cet article.")
        stock = StockEmplacement.objects.filter(
            emplacement=self.source, article=self.article, lot=self.lot).first()
        if stock is None or stock.quantite < self.quantite:
            raise ValidationError("Stock insuffisant dans l'emplacement source.")
        if not self.destination.actif:
            raise ValidationError("L'emplacement de destination n'est pas actif.")
        occupe = self.destination.contenu.aggregate(total=Sum("quantite"))["total"] or 0
        if occupe + self.quantite > self.destination.capacite:
            raise ValidationError("Capacité de l'emplacement de destination dépassée.")

    @transaction.atomic
    def save(self, *args, **kwargs):
        """Déplace le stock une seule fois, à la création du transfert."""
        if self._state.adding:
            # Verrouille les emplacements avant de vérifier les quantités.
            list(Emplacement.objects.select_for_update().filter(
                pk__in=[self.source_id, self.destination_id]).order_by("pk"))
            self.clean()
            StockEmplacement.objects.filter(
                emplacement=self.source, article=self.article, lot=self.lot
            ).update(quantite=F("quantite") - self.quantite)
            arrivee, _ = StockEmplacement.objects.get_or_create(
                emplacement=self.destination, article=self.article, lot=self.lot)
            StockEmplacement.objects.filter(pk=arrivee.pk).update(
                quantite=F("quantite") + self.quantite)
        super().save(*args, **kwargs)
