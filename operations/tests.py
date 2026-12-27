from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase

from articles.models import Article
from receptions.models import Emplacement, StockEmplacement

from .models import Inventaire, LigneInventaire, Transfert


class OperationsTests(TestCase):
    def setUp(self):
        self.article = Article.objects.create(
            reference="T1", designation="Test", stock_actuel=Decimal("10.5"))
        self.a = Emplacement.objects.create(code="A", capacite=100)
        self.b = Emplacement.objects.create(code="B", capacite=100)
        StockEmplacement.objects.create(
            emplacement=self.a, article=self.article, quantite=Decimal("10.5"))

    def test_ecart_decimal(self):
        ligne = LigneInventaire.objects.create(
            inventaire=Inventaire.objects.create(), article=self.article,
            quantite_comptee=Decimal("8"))
        self.assertEqual(ligne.ecart(), Decimal("-2.5"))

    def test_transfert_deplace_le_stock(self):
        Transfert.objects.create(
            article=self.article, source=self.a, destination=self.b, quantite=Decimal("2.5"))
        self.assertEqual(self.a.contenu.get().quantite, Decimal("8"))
        self.assertEqual(self.b.contenu.get().quantite, Decimal("2.5"))

    def test_transfert_refuse_si_stock_insuffisant(self):
        with self.assertRaises(ValidationError):
            Transfert.objects.create(
                article=self.article, source=self.a, destination=self.b, quantite=Decimal("20"))
        self.assertEqual(self.a.contenu.get().quantite, Decimal("10.5"))
