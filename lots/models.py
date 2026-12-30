from datetime import date

from django.conf import settings
from django.db import models
from django.db.models import Q


class Lot(models.Model):
    article = models.ForeignKey(
        'articles.Article',
        on_delete=models.PROTECT,
        related_name='lots',
    )
    numero_lot = models.CharField(max_length=50)
    date_peremption = models.DateField(null=True, blank=True)
    quantite = models.DecimalField(max_digits=12, decimal_places=3, default=0)
    date_creation = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.article.reference} - lot {self.numero_lot}"

    @property
    def jours_avant_peremption(self):
        if self.date_peremption is None:
            return None
        return (self.date_peremption - date.today()).days

    class Meta:
        verbose_name = "Lot"
        verbose_name_plural = "Lots"
        ordering = ['date_peremption', 'numero_lot']
        constraints = [
            models.UniqueConstraint(
                fields=['article', 'numero_lot'],
                name='lot_unique_par_article',
            ),
            models.CheckConstraint(
                condition=~models.Q(numero_lot=''), name='lot_numero_non_vide'),
            models.CheckConstraint(
                condition=models.Q(quantite__gte=0), name='lot_quantite_positive'),
        ]


class Ajustement(models.Model):
    TYPES = [
        ('CASSE', 'Casse'),
        ('REBUT', 'Rebut'),
        ('ECART', "Écart d'inventaire"),
    ]
    SENS = [
        ('MOINS', 'Retrait de stock'),
        ('PLUS', 'Ajout de stock'),
    ]
    STATUTS = [
        ('EN_ATTENTE', 'En attente'),
        ('VALIDE', 'Validé'),
        ('REFUSE', 'Refusé'),
    ]

    article = models.ForeignKey(
        'articles.Article', on_delete=models.PROTECT, related_name='ajustements')
    lot = models.ForeignKey(
        Lot, on_delete=models.PROTECT, null=True, blank=True, related_name='ajustements')
    type_ajustement = models.CharField(max_length=10, choices=TYPES, verbose_name="Type")
    sens = models.CharField(max_length=5, choices=SENS)
    quantite = models.DecimalField(max_digits=12, decimal_places=3)
    motif = models.TextField()
    reference = models.CharField(
        max_length=50, blank=True, verbose_name="Document d'origine")
    statut = models.CharField(max_length=10, choices=STATUTS, default='EN_ATTENTE')
    demandeur = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
        related_name='ajustements_demandes')
    decideur = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
        related_name='ajustements_decides')
    date_demande = models.DateTimeField(auto_now_add=True)
    date_decision = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Ajustement"
        verbose_name_plural = "Ajustements"
        ordering = ['-date_demande', '-pk']
        constraints = [
            models.CheckConstraint(
                condition=Q(quantite__gt=0), name='ajustement_quantite_positive'),
            models.CheckConstraint(
                condition=~Q(motif=''), name='ajustement_motif_non_vide'),
            models.CheckConstraint(
                condition=Q(type_ajustement__in=['CASSE', 'REBUT', 'ECART']),
                name='ajustement_type_valide'),
            models.CheckConstraint(
                condition=Q(sens__in=['MOINS', 'PLUS']), name='ajustement_sens_valide'),
            models.CheckConstraint(
                condition=Q(statut__in=['EN_ATTENTE', 'VALIDE', 'REFUSE']),
                name='ajustement_statut_valide'),
            # Une casse ou un rebut retire toujours du stock.
            models.CheckConstraint(
                condition=Q(type_ajustement='ECART') | Q(sens='MOINS'),
                name='ajustement_casse_rebut_retrait'),
            # En attente : ni décideur ni date. Traité : les deux sont obligatoires.
            models.CheckConstraint(
                condition=(
                    Q(statut='EN_ATTENTE', decideur__isnull=True, date_decision__isnull=True)
                    | (~Q(statut='EN_ATTENTE')
                       & Q(decideur__isnull=False, date_decision__isnull=False))),
                name='ajustement_decision_coherente'),
        ]

    def __str__(self):
        return f"{self.get_type_ajustement_display()} {self.article.reference} : {self.quantite}"