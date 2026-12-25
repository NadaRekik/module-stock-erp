"""Vérifie que la base elle-même refuse les données invalides, sans passer par les écrans."""
from unittest import mock

from django.contrib.auth.models import User
from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.db import DatabaseError, transaction
from django.db.models import ProtectedError
from django.test import SimpleTestCase, TestCase

from articles.models import Article
from configuration.models import Parametre
from lots.models import Lot
from receptions import services
from receptions.models import (
    DerogationCapacite, Emplacement, LigneReception, MouvementStock,
    Notification, Reception, StockEmplacement,
)

from .base_de_donnees import configuration_base


class ConfigurationBaseTests(SimpleTestCase):

    def test_sqlite_par_defaut(self):
        with mock.patch.dict('os.environ', clear=True):
            self.assertIn('sqlite3', configuration_base(mock.MagicMock())['ENGINE'])

    def test_chaque_moteur(self):
        for choix in ('postgresql', 'mysql', 'mariadb', 'oracle', 'sqlserver'):
            with self.subTest(choix), mock.patch.dict('os.environ', {'DB_ENGINE': choix}, clear=True):
                self.assertEqual(configuration_base(None)['NAME'], 'erp_stock')

    def test_moteur_inconnu(self):
        with mock.patch.dict('os.environ', {'DB_ENGINE': 'autre'}):
            with self.assertRaises(ImproperlyConfigured):
                configuration_base(None)


class ContraintesTests(TestCase):

    def setUp(self):
        self.user = User.objects.create_user('test')
        self.article = Article.objects.create(reference='A', designation='Article')
        self.autre = Article.objects.create(reference='B', designation='Autre')
        self.lot = Lot.objects.create(article=self.article, numero_lot='L1')
        self.emplacement = Emplacement.objects.create(code='E1', capacite=10)
        self.reception = Reception.objects.create(
            fournisseur='F', numero_commande='C', numero_avis='V', magasinier=self.user)
        self.ligne = LigneReception.objects.create(
            reception=self.reception, article=self.article,
            quantite_commandee=5, quantite_annoncee=5)

    def refuse(self, modele, **champs):
        with self.subTest(modele=modele.__name__, **champs):
            with self.assertRaises(DatabaseError), transaction.atomic():
                modele.objects.create(**champs)

    def refuse_maj(self, objet, **champs):
        with self.subTest(modele=type(objet).__name__, **champs):
            with self.assertRaises(DatabaseError), transaction.atomic():
                type(objet).objects.filter(pk=objet.pk).update(**champs)

    def test_article(self):
        self.refuse(Article, reference='A', designation='Doublon')
        self.refuse_maj(self.article, stock_actuel=-1)
        self.refuse_maj(self.article, seuil_minimum=-1)
        self.refuse_maj(self.article, unite='XX')
        self.refuse_maj(self.article, reference='')
        self.refuse_maj(self.article, designation='')

    def test_lot(self):
        self.refuse(Lot, article=self.article, numero_lot='L1')
        self.refuse_maj(self.lot, quantite=-1)
        self.refuse_maj(self.lot, numero_lot='')

    def test_parametre(self):
        parametre = Parametre.objects.first()
        self.refuse_maj(parametre, type_valeur='texte')
        self.refuse_maj(parametre, valeur='')
        self.refuse(Parametre, code=parametre.code, valeur='1', type_valeur='decimal')

    def test_reception(self):
        self.refuse_maj(self.reception, statut='XX')
        self.refuse_maj(self.reception, statut='RECUE')  # sans bon ni date
        self.refuse_maj(self.reception, numero_bon='BR-1')  # bon avant l'entrée en stock
        self.refuse_maj(self.ligne, quantite_commandee=0)
        self.refuse_maj(self.ligne, quantite_annoncee=-1)
        self.refuse_maj(self.ligne, quantite_recue=-1)
        self.refuse_maj(self.ligne, etat='XX')
        self.refuse(Notification, reception=self.reception, destinataire='XX', message='m')

    def test_emplacement_et_stock(self):
        self.refuse(Emplacement, code='E1', capacite=1)
        self.refuse_maj(self.emplacement, capacite=-1)
        self.refuse_maj(self.emplacement, code='')
        sans_lot = {'emplacement': self.emplacement, 'article': self.article}
        for champs in (sans_lot, {**sans_lot, 'lot': self.lot}):
            stock = StockEmplacement.objects.create(**champs)
            self.refuse(StockEmplacement, **champs)
            self.refuse_maj(stock, quantite=-1)
            self.refuse_maj(stock, cle_lot=999999)

    def test_mouvement(self):
        valide = {'article': self.article, 'utilisateur': self.user, 'quantite': 1}
        self.refuse(MouvementStock, **{**valide, 'type_mouvement': 'ENTREE', 'quantite': 0})
        self.refuse(MouvementStock, **valide, type_mouvement='RANGEMENT')  # sans emplacement
        self.refuse(MouvementStock, **valide, type_mouvement='XX')

    def test_derogation(self):
        valide = {
            'ligne': self.ligne, 'ligne_en_attente': self.ligne,
            'emplacement': self.emplacement, 'demandeur': self.user,
        }
        derogation = DerogationCapacite.objects.create(**valide)
        self.refuse(DerogationCapacite, **valide)  # déjà une demande en attente
        self.refuse_maj(derogation, statut='ACCORDEE')  # sans décideur
        self.refuse_maj(derogation, statut='XX')

    def test_suppression_protegee(self):
        with self.assertRaises(ProtectedError):
            self.article.delete()

    def test_lot_d_un_autre_article_refuse(self):
        with self.assertRaises(ValidationError):
            services.entrer_en_stock(self.autre, 1, self.user, lot=self.lot)
        with self.assertRaises(ValidationError):
            services.ranger(self.autre, 1, self.emplacement, self.user, lot=self.lot)
