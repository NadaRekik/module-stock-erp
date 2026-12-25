from datetime import timedelta

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from articles.models import Article

from . import services, stock_gateway


class ProcessusTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_superuser('admin', password='x')
        self.article = Article.objects.create(
            reference='A1', designation='Vis', stock_actuel=5000)

    def stock(self):
        self.article.refresh_from_db()
        return self.article.stock_actuel

    def reserver(self, quantite):
        return services.creer_reservation(
            self.article, quantite, self.user, timezone.now() + timedelta(days=1))

    def sortir(self, quantite, **options):
        return services.creer_sortie(self.article, quantite, self.user, **options)

    def test_reservation_bloque_le_stock(self):
        self.reserver(4000)
        self.assertEqual(stock_gateway.quantite_disponible(self.article), 1000)
        with self.assertRaises(ValidationError):
            self.sortir(1001)

    def test_validation_au_dela_du_seuil(self):
        self.assertEqual(self.sortir(1000).statut, 'APPROUVEE')
        grande = self.sortir(1001)
        with self.assertRaises(ValidationError):
            services.confirmer_sortie(grande)
        services.valider_sortie(grande, self.user, True)
        services.confirmer_sortie(grande)
        self.assertEqual(self.stock(), 3999)

    def test_sortie_utilise_la_reservation(self):
        reservation = self.reserver(100)
        sortie = self.sortir(100, reservation=reservation)
        with self.assertRaises(ValidationError):
            services.annuler_reservation(reservation)
        services.confirmer_sortie(sortie)
        reservation.refresh_from_db()
        self.assertEqual(reservation.statut, 'UTILISEE')
        self.assertEqual(self.stock(), 4900)

    def test_retour(self):
        sortie = self.sortir(10)
        services.confirmer_sortie(sortie)
        bon = services.creer_retour(sortie, 6, self.user, 'surplus')
        casse = services.creer_retour(sortie, 4, self.user, 'choc')
        with self.assertRaises(ValidationError):
            services.creer_retour(sortie, 1, self.user, 'trop')
        for retour, bon_etat in ((bon, True), (casse, False)):
            services.decider_retour(retour, True)
            services.controler_retour(retour, bon_etat)
        self.assertEqual(self.stock(), 4996)

    def test_pages(self):
        self.client.force_login(self.user)
        self.reserver(1)
        sortie = self.sortir(2000)
        services.valider_sortie(sortie, self.user, True)
        services.confirmer_sortie(sortie)
        services.creer_retour(sortie, 1, self.user, 'test')
        for nom in ('reservation_liste', 'reservation_creer', 'sortie_liste',
                    'sortie_creer', 'retour_liste', 'retour_creer'):
            self.assertEqual(self.client.get(reverse(f'sorties:{nom}')).status_code, 200)
        self.assertEqual(
            self.client.get(reverse('sorties:sortie_bon', args=[sortie.pk])).status_code, 200)
