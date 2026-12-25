from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Q


class Quantite(models.DecimalField):
    """Même format que les lots et les réservations : 12 chiffres dont 3 décimales."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault('max_digits', 12)
        kwargs.setdefault('decimal_places', 3)
        super().__init__(*args, **kwargs)

    def deconstruct(self):
        nom, _, args, kwargs = super().deconstruct()
        return nom, 'django.db.models.DecimalField', args, kwargs


class Reception(models.Model):
    STATUTS = [
        ('A_COMPTER', 'À compter'),
        ('A_CONTROLER', 'Contrôle qualité à faire'),
        ('NON_CONFORME', 'Non conforme, écart à déclarer'),
        ('ECART_NOTIFIE', 'Écart notifié au fournisseur'),
        ('A_LOTIR', 'Lots à saisir'),
        ('RECUE', 'Reçue, à ranger'),
        ('RANGEE', 'Mise en stock'),
    ]

    fournisseur = models.CharField(max_length=150, verbose_name="Fournisseur")
    numero_commande = models.CharField(max_length=50, verbose_name="N° commande d'achat")
    numero_avis = models.CharField(max_length=50, verbose_name="N° avis d'expédition")
    statut = models.CharField(max_length=15, choices=STATUTS, default='A_COMPTER')
    numero_bon = models.CharField(
        max_length=20, unique=True, null=True, blank=True, verbose_name="N° bon de réception"
    )
    motif_ecart = models.TextField(blank=True, verbose_name="Description de l'écart")
    magasinier = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='receptions'
    )
    date_creation = models.DateTimeField(auto_now_add=True)
    date_reception = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Réception"
        verbose_name_plural = "Réceptions"
        ordering = ['-date_creation', '-pk']
        constraints = [
            models.CheckConstraint(
                condition=Q(statut__in=[
                    'A_COMPTER', 'A_CONTROLER', 'NON_CONFORME', 'ECART_NOTIFIE',
                    'A_LOTIR', 'RECUE', 'RANGEE']),
                name='reception_statut_valide'),
            # Un bon existe si, et seulement si, la marchandise est entrée en stock.
            models.CheckConstraint(
                condition=(
                    Q(statut__in=['RECUE', 'RANGEE'],
                      numero_bon__isnull=False, date_reception__isnull=False)
                    | (~Q(statut__in=['RECUE', 'RANGEE'])
                       & Q(numero_bon__isnull=True, date_reception__isnull=True))),
                name='reception_bon_si_recue'),
        ]

    def __str__(self):
        return self.numero_bon or f"Réception n° {self.pk}"


class LigneReception(models.Model):
    ETATS = [('BON', 'Bon état'), ('ABIME', 'Abîmé')]

    reception = models.ForeignKey(Reception, on_delete=models.CASCADE, related_name='lignes')
    article = models.ForeignKey(
        'articles.Article', on_delete=models.PROTECT, related_name='lignes_reception'
    )
    quantite_commandee = Quantite(
        validators=[MinValueValidator(0)], verbose_name="Qté commandée"
    )
    quantite_annoncee = Quantite(
        validators=[MinValueValidator(0)], verbose_name="Qté annoncée (avis)"
    )
    quantite_recue = Quantite(
        null=True, blank=True, validators=[MinValueValidator(0)], verbose_name="Qté reçue"
    )
    etat = models.CharField(max_length=5, choices=ETATS, default='BON', verbose_name="État apparent")
    qualite_conforme = models.BooleanField(null=True, blank=True, verbose_name="Qualité conforme")
    commentaire_qualite = models.CharField(max_length=255, blank=True, verbose_name="Commentaire")
    numero_lot = models.CharField(max_length=50, blank=True, verbose_name="N° de lot")
    date_peremption = models.DateField(null=True, blank=True, verbose_name="Date de péremption")
    lot = models.ForeignKey('lots.Lot', on_delete=models.PROTECT, null=True, blank=True)
    emplacement = models.ForeignKey(
        'Emplacement', on_delete=models.PROTECT, null=True, blank=True,
        related_name='lignes_reception', verbose_name="Emplacement de rangement",
    )

    class Meta:
        verbose_name = "Ligne de réception"
        verbose_name_plural = "Lignes de réception"
        ordering = ['pk']
        constraints = [
            models.CheckConstraint(
                condition=Q(quantite_commandee__gt=0), name='ligne_commandee_positive'),
            models.CheckConstraint(
                condition=Q(quantite_annoncee__gte=0), name='ligne_annoncee_positive'),
            models.CheckConstraint(
                condition=Q(quantite_recue__isnull=True) | Q(quantite_recue__gte=0),
                name='ligne_recue_positive'),
            models.CheckConstraint(
                condition=Q(etat__in=['BON', 'ABIME']), name='ligne_etat_valide'),
        ]

    def __str__(self):
        return f"{self.reception} - {self.article.reference}"

    @property
    def ecart_documents(self):
        """Écart entre l'avis d'expédition et la commande d'achat."""
        return self.quantite_annoncee - self.quantite_commandee

    @property
    def conforme(self):
        return (
            self.quantite_recue == self.quantite_commandee
            and self.etat == 'BON'
            and self.qualite_conforme is not False
        )

    @property
    def derogation_en_attente(self):
        return self.derogations.filter(statut='EN_ATTENTE').first()


class Notification(models.Model):
    """Message envoyé à l'extérieur du module (simulé : il est seulement enregistré)."""

    DESTINATAIRES = [('FOURNISSEUR', 'Fournisseur'), ('COMPTABILITE', 'Comptabilité')]

    destinataire = models.CharField(max_length=15, choices=DESTINATAIRES)
    reception = models.ForeignKey(
        Reception, on_delete=models.CASCADE, related_name='notifications'
    )
    message = models.TextField()
    date = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date', '-pk']
        constraints = [
            models.CheckConstraint(
                condition=Q(destinataire__in=['FOURNISSEUR', 'COMPTABILITE']),
                name='notification_destinataire_valide'),
        ]

    def __str__(self):
        return f"{self.get_destinataire_display()} - {self.reception}"


class Emplacement(models.Model):
    code = models.CharField(max_length=30, unique=True, verbose_name="Code")
    description = models.CharField(max_length=150, blank=True, verbose_name="Description")
    capacite = Quantite(validators=[MinValueValidator(0)], verbose_name="Capacité")
    actif = models.BooleanField(default=True, verbose_name="Actif")

    class Meta:
        verbose_name = "Emplacement"
        verbose_name_plural = "Emplacements"
        ordering = ['code']
        constraints = [
            models.CheckConstraint(condition=~Q(code=''), name='emplacement_code_non_vide'),
            models.CheckConstraint(
                condition=Q(capacite__gte=0), name='emplacement_capacite_positive'),
        ]

    def __str__(self):
        return self.code


class StockEmplacement(models.Model):
    """Quantité d'un article (et d'un lot) rangée dans un emplacement."""

    emplacement = models.ForeignKey(Emplacement, on_delete=models.PROTECT, related_name='contenu')
    article = models.ForeignKey(
        'articles.Article', on_delete=models.PROTECT, related_name='stocks_emplacement'
    )
    lot = models.ForeignKey('lots.Lot', on_delete=models.PROTECT, null=True, blank=True)
    # Numéro du lot, ou 0 sans lot. Une contrainte UNIQUE ignore les NULL sur la plupart
    # des bases : ce champ rend l'unicité identique partout.
    cle_lot = models.PositiveBigIntegerField(default=0, editable=False)
    quantite = Quantite(default=0)

    class Meta:
        verbose_name = "Stock par emplacement"
        verbose_name_plural = "Stocks par emplacement"
        ordering = ['emplacement__code', 'article__reference']
        constraints = [
            models.UniqueConstraint(
                fields=['emplacement', 'article', 'cle_lot'], name='stock_emplacement_unique'),
            models.CheckConstraint(
                condition=Q(lot__isnull=True, cle_lot=0)
                | Q(lot__isnull=False, cle_lot=F('lot')),
                name='stock_emplacement_cle_lot'),
            models.CheckConstraint(
                condition=Q(quantite__gte=0), name='stock_emplacement_positif'),
        ]

    def __str__(self):
        return f"{self.emplacement} : {self.article.reference} ({self.quantite})"

    def save(self, *args, **kwargs):
        self.cle_lot = self.lot_id or 0
        super().save(*args, **kwargs)


class DerogationCapacite(models.Model):
    STATUTS = [
        ('EN_ATTENTE', 'En attente'), ('ACCORDEE', 'Accordée'), ('REFUSEE', 'Refusée'),
    ]

    ligne = models.ForeignKey(LigneReception, on_delete=models.CASCADE, related_name='derogations')
    # Rempli tant que la demande est en attente, vide ensuite. Comme il est unique,
    # la base garantit une seule demande en attente par ligne.
    ligne_en_attente = models.OneToOneField(
        LigneReception, on_delete=models.CASCADE, null=True, blank=True,
        editable=False, related_name='+',
    )
    emplacement = models.ForeignKey(Emplacement, on_delete=models.PROTECT)
    statut = models.CharField(max_length=10, choices=STATUTS, default='EN_ATTENTE')
    demandeur = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='derogations_demandees'
    )
    decideur = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True,
        related_name='derogations_decidees',
    )
    date_demande = models.DateTimeField(auto_now_add=True)
    date_decision = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Dérogation de capacité"
        verbose_name_plural = "Dérogations de capacité"
        ordering = ['-date_demande', '-pk']
        constraints = [
            models.CheckConstraint(
                condition=Q(statut__in=['EN_ATTENTE', 'ACCORDEE', 'REFUSEE']),
                name='derogation_statut_valide'),
            # En attente : ni décideur ni date. Traitée : les deux sont obligatoires.
            models.CheckConstraint(
                condition=(
                    Q(statut='EN_ATTENTE', decideur__isnull=True, date_decision__isnull=True,
                      ligne_en_attente__isnull=False)
                    | (~Q(statut='EN_ATTENTE')
                       & Q(decideur__isnull=False, date_decision__isnull=False,
                           ligne_en_attente__isnull=True))),
                name='derogation_decision_coherente'),
        ]

    def __str__(self):
        return f"{self.ligne} vers {self.emplacement} ({self.get_statut_display()})"


class MouvementStock(models.Model):
    """Traçabilité : jamais modifié ni supprimé après création."""

    TYPES = [('ENTREE', 'Entrée en stock'), ('RANGEMENT', 'Rangement')]

    type_mouvement = models.CharField(max_length=10, choices=TYPES, verbose_name="Type")
    article = models.ForeignKey(
        'articles.Article', on_delete=models.PROTECT, related_name='mouvements'
    )
    lot = models.ForeignKey('lots.Lot', on_delete=models.PROTECT, null=True, blank=True)
    emplacement = models.ForeignKey(Emplacement, on_delete=models.PROTECT, null=True, blank=True)
    quantite = Quantite()
    reference = models.CharField(max_length=50, blank=True, verbose_name="Document d'origine")
    utilisateur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    date = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Mouvement de stock"
        verbose_name_plural = "Mouvements de stock"
        ordering = ['-date', '-pk']
        constraints = [
            models.CheckConstraint(condition=Q(quantite__gt=0), name='mouvement_quantite_positive'),
            models.CheckConstraint(
                condition=Q(type_mouvement='ENTREE')
                | Q(type_mouvement='RANGEMENT', emplacement__isnull=False),
                name='mouvement_type_valide'),
        ]

    def __str__(self):
        return f"{self.get_type_mouvement_display()} {self.article.reference} : {self.quantite}"
