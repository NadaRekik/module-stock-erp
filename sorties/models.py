from django.conf import settings
from django.db import models


class Reservation(models.Model):
    """Stock réservé pour un besoin, pendant une durée limitée."""

    STATUTS = [
        ('ACTIVE', 'Active'),
        ('UTILISEE', 'Utilisée'),
        ('EXPIREE', 'Expirée'),
        ('ANNULEE', 'Annulée'),
    ]

    article = models.ForeignKey(
        'articles.Article',
        on_delete=models.PROTECT,
        related_name='reservations',
        verbose_name="Article",
    )
    quantite_demandee = models.DecimalField(
        max_digits=12, decimal_places=3, verbose_name="Quantité demandée"
    )
    quantite_reservee = models.DecimalField(
        max_digits=12, decimal_places=3, default=0, verbose_name="Quantité réservée"
    )
    reservation_partielle_autorisee = models.BooleanField(
        default=False, verbose_name="Réservation partielle autorisée"
    )
    statut = models.CharField(
        max_length=10, choices=STATUTS, default='ACTIVE', verbose_name="Statut"
    )
    besoin = models.CharField(
        max_length=255, blank=True, verbose_name="Besoin (commande, motif…)"
    )
    date_expiration = models.DateTimeField(verbose_name="Date d'expiration")
    demandeur = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='reservations',
        verbose_name="Demandeur",
    )
    date_creation = models.DateTimeField(
        auto_now_add=True, verbose_name="Date de création"
    )
    date_modification = models.DateTimeField(
        auto_now=True, verbose_name="Date de modification"
    )

    class Meta:
        verbose_name = "Réservation"
        verbose_name_plural = "Réservations"
        ordering = ['-date_creation']

    def __str__(self):
        return f"Réservation {self.pk} - {self.article} ({self.quantite_reservee})"