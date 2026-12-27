from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.test import TestCase
from django.urls import reverse

from .forms import ArticleForm
from .models import Article


class ArticleTests(TestCase):

    def setUp(self):
        self.admin = User.objects.create_user('admin_test')
        self.admin.groups.add(Group.objects.get(name='Administrateur'))
        self.magasinier = User.objects.create_user('magasinier_test')
        self.magasinier.groups.add(Group.objects.get(name='Magasinier'))
        self.donnees = {
            'reference': 'vis-01', 'designation': 'Vis 4 mm', 'categorie': 'Quincaillerie',
            'unite': 'U', 'seuil_minimum': '10',
        }

    def test_creation_et_historique(self):
        self.client.force_login(self.admin)
        self.client.post(reverse('articles:creer'), self.donnees)
        article = Article.objects.get(reference='VIS-01')
        self.assertEqual(article.historique.get().champ, 'Création')

    def test_modification_historisee_sans_toucher_au_stock(self):
        article = Article.objects.create(
            reference='VIS-01', designation='Vis 4 mm', categorie='Quincaillerie',
            seuil_minimum=10, stock_actuel=50)
        self.client.force_login(self.admin)
        self.client.post(reverse('articles:modifier', args=[article.pk]),
                         {**self.donnees, 'seuil_minimum': '25'})
        article.refresh_from_db()
        self.assertEqual(article.seuil_minimum, Decimal('25'))
        self.assertEqual(article.stock_actuel, Decimal('50'))
        self.assertEqual(article.historique.get().champ, 'Seuil minimum')

    def test_reference_en_double_refusee(self):
        Article.objects.create(reference='VIS-01', designation='Autre')
        self.assertIn('reference', ArticleForm(self.donnees).errors)

    def test_champs_obligatoires_et_seuil_negatif(self):
        form = ArticleForm({'reference': '', 'unite': 'U', 'seuil_minimum': '-1'})
        self.assertEqual(set(form.errors), {'reference', 'designation', 'categorie', 'seuil_minimum'})

    def test_magasinier_consulte_mais_ne_modifie_pas(self):
        self.client.force_login(self.magasinier)
        self.assertEqual(self.client.get(reverse('articles:liste')).status_code, 200)
        self.assertEqual(self.client.get(reverse('articles:creer')).status_code, 403)
