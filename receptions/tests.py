from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from articles.models import Article
from configuration.models import Parametre
from lots.models import Lot

from . import services
from .models import Emplacement, MouvementStock, Reception, StockEmplacement


class Base(TestCase):

    def setUp(self):
        self.admin = User.objects.create_user('admin_test')
        self.admin.groups.add(Group.objects.get(name='Administrateur'))
        self.magasinier = User.objects.create_user('magasinier_test')
        self.magasinier.groups.add(Group.objects.get(name='Magasinier'))
        self.article = Article.objects.create(reference='VIS-01', designation='Vis')
        self.client.force_login(self.magasinier)

    def parametre(self, code, valeur):
        Parametre.objects.filter(code=code).update(valeur=valeur)

    def creer(self, quantite=10):
        reception = Reception.objects.create(
            fournisseur='ACME', numero_commande='CA-1', numero_avis='AV-1',
            magasinier=self.magasinier)
        reception.lignes.create(
            article=self.article, quantite_commandee=quantite, quantite_annoncee=quantite)
        return reception

    def etape(self, reception, etape, **champs):
        """Envoie le formulaire web de l'étape pour l'unique ligne."""
        donnees = {
            'etape': etape, 'form-TOTAL_FORMS': 1, 'form-INITIAL_FORMS': 1,
            'form-0-id': reception.lignes.get().pk,
            **{f'form-0-{nom}': valeur for nom, valeur in champs.items()},
        }
        reponse = self.client.post(reverse('receptions:etape', args=[reception.pk]), donnees)
        reception.refresh_from_db()
        self.article.refresh_from_db()
        return reponse

    def recue(self, quantite=10):
        """Réception déjà entrée en stock, sans lot."""
        self.parametre('LOTS_ACTIVE', 'false')
        reception = self.creer(quantite)
        self.etape(reception, 'A_COMPTER', quantite_recue=quantite, etat='BON')
        self.assertEqual(reception.statut, 'RECUE')
        return reception


class ReceptionTests(Base):

    def test_creation_par_le_formulaire(self):
        self.client.post(reverse('receptions:creer'), {
            'fournisseur': 'ACME', 'numero_commande': 'CA-1', 'numero_avis': 'AV-1',
            'lignes-TOTAL_FORMS': 5, 'lignes-INITIAL_FORMS': 0,
            'lignes-0-article': self.article.pk,
            'lignes-0-quantite_commandee': 10, 'lignes-0-quantite_annoncee': 8,
        })
        ligne = Reception.objects.get().lignes.get()
        self.assertEqual(ligne.ecart_documents, Decimal('-2'))

    def test_parcours_complet_avec_qualite_et_lots(self):
        self.parametre('QUALITE_CONTROLE_ACTIF', 'true')
        reception = self.creer()
        self.etape(reception, 'A_COMPTER', quantite_recue=10, etat='BON')
        self.assertEqual(reception.statut, 'A_CONTROLER')
        self.etape(reception, 'A_CONTROLER', qualite_conforme='oui')
        self.assertEqual(reception.statut, 'A_LOTIR')
        self.assertEqual(self.article.stock_actuel, 0)
        self.etape(reception, 'A_LOTIR', numero_lot='L1', date_peremption='2027-06-30')
        self.assertEqual(reception.statut, 'RECUE')
        self.assertTrue(reception.numero_bon.startswith('BR-'))
        self.assertEqual(self.article.stock_actuel, 10)
        self.assertEqual(Lot.objects.get().quantite, 10)
        self.assertEqual(reception.notifications.get().destinataire, 'COMPTABILITE')

    def test_sans_qualite_ni_lots(self):
        self.recue()
        self.assertEqual(self.article.stock_actuel, 10)
        self.assertEqual(Lot.objects.count(), 0)

    def test_quantite_differente_donne_un_ecart_sans_entree(self):
        reception = self.creer()
        self.etape(reception, 'A_COMPTER', quantite_recue=7, etat='BON')
        self.assertEqual(reception.statut, 'NON_CONFORME')
        self.client.post(reverse('receptions:etape', args=[reception.pk]), {'motif': 'Manque 3'})
        reception.refresh_from_db()
        self.assertEqual(reception.statut, 'ECART_NOTIFIE')
        self.assertEqual(reception.notifications.get().destinataire, 'FOURNISSEUR')
        self.assertEqual(self.article.stock_actuel, 0)

    def test_marchandise_abimee_non_conforme(self):
        reception = self.creer()
        self.etape(reception, 'A_COMPTER', quantite_recue=10, etat='ABIME')
        self.assertEqual(reception.statut, 'NON_CONFORME')

    def test_qualite_refusee_non_conforme(self):
        self.parametre('QUALITE_CONTROLE_ACTIF', 'true')
        reception = self.creer()
        self.etape(reception, 'A_COMPTER', quantite_recue=10, etat='BON')
        self.etape(reception, 'A_CONTROLER', qualite_conforme='non')
        self.assertEqual(reception.statut, 'NON_CONFORME')

    def test_double_envoi_ne_double_pas_le_stock(self):
        reception = self.recue()
        self.etape(reception, 'A_COMPTER', quantite_recue=10, etat='BON')
        with self.assertRaises(ValidationError):
            services.enregistrer_comptage(reception, list(reception.lignes.all()), self.magasinier)
        self.article.refresh_from_db()
        self.assertEqual(self.article.stock_actuel, 10)

    def test_lot_existant_avec_autre_date_refuse(self):
        Lot.objects.create(article=self.article, numero_lot='L1', date_peremption='2027-01-01')
        reception = self.creer()
        self.etape(reception, 'A_COMPTER', quantite_recue=10, etat='BON')
        reponse = self.etape(reception, 'A_LOTIR', numero_lot='L1', date_peremption='2028-01-01')
        self.assertContains(reponse, 'autre date de péremption')
        self.assertEqual(reception.statut, 'A_LOTIR')
        self.assertEqual(self.article.stock_actuel, 0)

    def test_utilisateur_sans_groupe_refuse(self):
        self.client.force_login(User.objects.create_user('visiteur'))
        self.assertEqual(self.client.get(reverse('receptions:creer')).status_code, 403)


class MiseEnStockTests(Base):

    def setUp(self):
        super().setUp()
        self.petit = Emplacement.objects.create(code='A1', capacite=5)
        self.moyen = Emplacement.objects.create(code='A2', capacite=20)
        self.grand = Emplacement.objects.create(code='A3', capacite=100)

    def ranger(self, reception, emplacement):
        ligne = reception.lignes.get()
        self.client.post(reverse('receptions:ranger', args=[ligne.pk]),
                         {'emplacement': emplacement.pk})
        reception.refresh_from_db()
        return ligne

    def decider(self, ligne, decision):
        return self.client.post(
            reverse('receptions:derogation_decider', args=[ligne.derogations.get().pk]),
            {'decision': decision})

    def test_proposition_la_plus_ajustee(self):
        self.assertEqual(services.proposer_emplacement(self.article, 10), self.moyen)

    def test_proposition_prefere_le_meme_article(self):
        services.ranger(self.article, 1, self.grand, self.magasinier)
        self.assertEqual(services.proposer_emplacement(self.article, 10), self.grand)

    def test_aucune_place(self):
        self.assertIsNone(services.proposer_emplacement(self.article, 500))

    def test_rangement_simple(self):
        reception = self.recue()
        self.ranger(reception, self.moyen)
        self.assertEqual(reception.statut, 'RANGEE')
        self.assertEqual(StockEmplacement.objects.get().quantite, 10)
        self.assertEqual(MouvementStock.objects.filter(type_mouvement='RANGEMENT').count(), 1)
        self.article.refresh_from_db()
        self.assertEqual(self.article.stock_actuel, 10)  # ranger n'ajoute pas de stock

    def test_derogation_accordee(self):
        reception = self.recue()
        ligne = self.ranger(reception, self.petit)
        self.assertEqual(StockEmplacement.objects.count(), 0)
        self.client.force_login(self.admin)
        self.decider(ligne, 'accorder')
        reception.refresh_from_db()
        self.assertEqual(reception.statut, 'RANGEE')
        self.assertEqual(StockEmplacement.objects.get().emplacement, self.petit)

    def test_derogation_refusee_puis_reaffectation(self):
        reception = self.recue()
        ligne = self.ranger(reception, self.petit)
        self.client.force_login(self.admin)
        self.decider(ligne, 'refuser')
        self.ranger(reception, self.moyen)
        self.assertEqual(reception.statut, 'RANGEE')
        self.assertEqual(StockEmplacement.objects.get().emplacement, self.moyen)

    def test_magasinier_ne_decide_pas(self):
        ligne = self.ranger(self.recue(), self.petit)
        self.assertEqual(self.decider(ligne, 'accorder').status_code, 403)

    def test_toutes_les_pages_s_affichent(self):
        reception = self.recue()
        attente = self.creer()
        ligne = self.ranger(reception, self.petit)
        self.client.force_login(self.admin)
        urls = [reverse(f'receptions:{nom}') for nom in (
            'liste', 'creer', 'rangement_liste', 'emplacement_liste', 'mouvement_liste')]
        urls += [reverse('receptions:detail', args=[reception.pk]),
                 reverse('receptions:etape', args=[attente.pk]),
                 reverse('articles:detail', args=[self.article.pk])]
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)
        self.decider(ligne, 'refuser')
        self.assertContains(
            self.client.get(reverse('receptions:ranger', args=[ligne.pk])), 'Emplacement proposé')
