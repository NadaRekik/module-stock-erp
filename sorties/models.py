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

class Sortie(models.Model):
    """Demande de sortie de stock, avec validation au-delà d'un seuil."""

    STATUTS = [
        ('EN_ATTENTE', 'En attente de validation'),
        ('APPROUVEE', 'Approuvée, à préparer'),
        ('REFUSEE', 'Refusée'),
        ('CONFIRMEE', 'Confirmée'),
    ]
    EN_COURS = ('EN_ATTENTE', 'APPROUVEE')

    article = models.ForeignKey('articles.Article', on_delete=models.PROTECT,
                                related_name='sorties')
    quantite = models.DecimalField("Quantité", max_digits=12, decimal_places=3)
    motif = models.CharField(max_length=255, blank=True)
    reservation = models.ForeignKey(Reservation, on_delete=models.PROTECT,
                                    null=True, blank=True, related_name='sorties')
    statut = models.CharField(max_length=10, choices=STATUTS)
    demandeur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                  related_name='sorties_demandees')
    validateur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                   null=True, blank=True,
                                   related_name='sorties_validees')
    date_creation = models.DateTimeField(auto_now_add=True)
    date_confirmation = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-date_creation']

    def __str__(self):
        return f"BS-{self.pk} - {self.article} ({self.quantite:.0f})"


class Retour(models.Model):
    """Retour d'articles issus d'une sortie confirmée."""

    STATUTS = [
        ('DEMANDE', 'Demandé'),
        ('ACCEPTE', 'Accepté, à contrôler'),
        ('REFUSE', 'Refusé'),
        ('EN_STOCK', 'Remis en stock'),
        ('REBUT', 'Mis au rebut'),
    ]

    sortie = models.ForeignKey(Sortie, on_delete=models.PROTECT, related_name='retours')
    quantite = models.DecimalField("Quantité", max_digits=12, decimal_places=3)
    motif = models.CharField(max_length=255)
    statut = models.CharField(max_length=10, choices=STATUTS, default='DEMANDE')
    demandeur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                  related_name='retours')
    date_creation = models.DateTimeField(auto_now_add=True)
    date_controle = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-date_creation']

    def __str__(self):
        return f"BR-{self.pk} - {self.sortie.article} ({self.quantite:.0f})"
