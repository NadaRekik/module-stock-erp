from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Sum

from articles.models import Article
from receptions.models import StockEmplacement


def decimal(**options):
    return models.DecimalField(max_digits=12, decimal_places=3, **options)


POSITIVE = MinValueValidator(Decimal("0.001"))


class Inventaire(models.Model):
    STATUTS = [
        ("EN_COURS", "Comptage en cours"), ("RECOMPTAGE", "À recompter"),
        ("A_VALIDER", "À valider par le responsable"), ("CLOTURE", "Clôturé"),
    ]
    OUVERTS = ["EN_COURS", "RECOMPTAGE", "A_VALIDER"]
    SAISIE = ["EN_COURS", "RECOMPTAGE"]

    date = models.DateField(auto_now_add=True)
    statut = models.CharField(max_length=12, choices=STATUTS, default="EN_COURS")

    def __str__(self):
        return f"Inventaire {self.pk}"


class LigneInventaire(models.Model):
    inventaire = models.ForeignKey(Inventaire, on_delete=models.CASCADE, related_name="lignes")
    article = models.ForeignKey(Article, on_delete=models.PROTECT)
    emplacement = models.ForeignKey(
        "receptions.Emplacement", on_delete=models.PROTECT, null=True, blank=True)
    quantite_theorique = decimal(editable=False)
    quantite_comptee = decimal(null=True, blank=True, validators=[MinValueValidator(0)])

    def save(self, *args, **kwargs):
        ancienne = LigneInventaire.objects.filter(pk=self.pk).first()
        # La quantité théorique est figée tant que la ligne porte sur le même stock.
        if ancienne is None or (ancienne.article_id, ancienne.emplacement_id) != (
                self.article_id, self.emplacement_id):
            if self.emplacement_id:
                self.quantite_theorique = StockEmplacement.objects.filter(
                    article=self.article, emplacement=self.emplacement
                ).aggregate(total=Sum("quantite"))["total"] or 0
            else:
                self.quantite_theorique = self.article.stock_actuel
        super().save(*args, **kwargs)

    def ecart(self):
        if self.quantite_theorique is None or self.quantite_comptee is None:
            return None
        return self.quantite_comptee - self.quantite_theorique


class Seuil(models.Model):
    # Le minimum est celui de la fiche article (seuil_minimum).
    article = models.OneToOneField(Article, on_delete=models.CASCADE)
    quantite_a_commander = decimal(validators=[POSITIVE])

    def __str__(self):
        return f"Seuil {self.article}"


class DemandeAchat(models.Model):
    STATUTS = [
        ("PROPOSEE", "Proposition à valider"), ("REFUSEE", "Proposition refusée"),
        ("COMMANDEE", "Envoyée au fournisseur"), ("RECUE", "Reçue"),
    ]
    OUVERTES = ["PROPOSEE", "COMMANDEE"]

    date = models.DateField(auto_now_add=True)
    article = models.ForeignKey(Article, on_delete=models.PROTECT)
    quantite = decimal(validators=[POSITIVE])
    statut = models.CharField(max_length=10, choices=STATUTS, default="PROPOSEE")
    fournisseur = models.CharField(max_length=150, blank=True)
    date_livraison_prevue = models.DateField(null=True, blank=True)
    date_relance = models.DateField(null=True, blank=True)

    def __str__(self):
        return f"DA-{self.pk} {self.article.reference}" if self.pk else "Demande d'achat"


class Transfert(models.Model):
    STATUTS = [
        ("A_VALIDER", "À valider"), ("EN_TRANSIT", "En transit"), ("TERMINE", "Terminé"),
        ("NON_CONFORME", "Reçu avec écart"), ("ANNULE", "Annulé"),
    ]

    date = models.DateField(auto_now_add=True)
    article = models.ForeignKey(Article, on_delete=models.PROTECT)
    lot = models.ForeignKey("lots.Lot", on_delete=models.PROTECT, null=True, blank=True)
    source = models.ForeignKey(
        "receptions.Emplacement", on_delete=models.PROTECT, related_name="departs")
    destination = models.ForeignKey(
        "receptions.Emplacement", on_delete=models.PROTECT, related_name="arrivees")
    quantite = decimal(validators=[POSITIVE])
    quantite_recue = decimal(null=True, blank=True, validators=[MinValueValidator(0)])
    statut = models.CharField(max_length=12, choices=STATUTS, default="A_VALIDER")

    def __str__(self):
        return f"Transfert {self.article.reference} : {self.source} vers {self.destination}"

    def clean(self):
        if not (self.article_id and self.source_id and self.destination_id):
            return
        if self.source_id == self.destination_id:
            raise ValidationError("La source et la destination doivent être différentes.")
        if self.lot_id and self.lot.article_id != self.article_id:
            raise ValidationError("Ce lot n'appartient pas à cet article.")
