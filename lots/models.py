from datetime import date

from django.db import models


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