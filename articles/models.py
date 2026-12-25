from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q


class Article(models.Model):
    UNITES = [
        ('U', 'Unité'),
        ('KG', 'Kilogramme'),
        ('L', 'Litre'),
        ('M', 'Mètre'),
        ('BOITE', 'Boîte'),
        ('PALETTE', 'Palette'),
    ]

    reference = models.CharField(max_length=50, unique=True, verbose_name="Référence")
    designation = models.CharField(max_length=200, verbose_name="Désignation")
    categorie = models.CharField(max_length=100, default='', verbose_name="Catégorie")
    unite = models.CharField(
        max_length=10, choices=UNITES, default='U', verbose_name="Unité de stock"
    )
    seuil_minimum = models.DecimalField(
        max_digits=12, decimal_places=3, default=0,
        validators=[MinValueValidator(0)], verbose_name="Seuil minimum",
    )
    # Decimal comme les quantités des lots et des réservations.
    # Modifié uniquement par les processus (réception, sortie...), jamais à la main.
    stock_actuel = models.DecimalField(
        max_digits=12, decimal_places=3, default=0, verbose_name="Stock actuel"
    )

    class Meta:
        verbose_name = "Article"
        verbose_name_plural = "Articles"
        ordering = ['reference']
        constraints = [
            models.CheckConstraint(
                condition=~Q(reference=''), name='article_reference_non_vide'),
            models.CheckConstraint(
                condition=~Q(designation=''), name='article_designation_non_vide'),
            models.CheckConstraint(
                condition=Q(unite__in=['U', 'KG', 'L', 'M', 'BOITE', 'PALETTE']),
                name='article_unite_valide'),
            models.CheckConstraint(
                condition=Q(seuil_minimum__gte=0), name='article_seuil_positif'),
            models.CheckConstraint(
                condition=Q(stock_actuel__gte=0), name='article_stock_positif',
                violation_error_message="Le stock ne peut pas devenir négatif."),
        ]

    def __str__(self):
        return f"{self.reference} - {self.designation}"

    @property
    def seuil_atteint(self):
        return self.stock_actuel <= self.seuil_minimum


class HistoriqueArticle(models.Model):
    """Une ligne par champ modifié sur la fiche article."""

    article = models.ForeignKey(
        Article, on_delete=models.CASCADE, related_name='historique'
    )
    champ = models.CharField(max_length=50)
    ancienne_valeur = models.CharField(max_length=200, blank=True)
    nouvelle_valeur = models.CharField(max_length=200, blank=True)
    utilisateur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    date = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Historique d'article"
        verbose_name_plural = "Historique des articles"
        ordering = ['-date', '-pk']

    def __str__(self):
        return f"{self.article.reference} : {self.champ}"
