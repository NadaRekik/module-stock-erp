from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from .forms import ParametreForm
from .models import Parametre
from .services import get_parametre


class GetParametreTests(TestCase):
    # Les 4 paramètres initiaux viennent de la migration de données.

    def test_booleen_vrai(self):
        self.assertIs(get_parametre('LOTS_ACTIVE'), True)

    def test_booleen_faux(self):
        self.assertIs(get_parametre('QUALITE_CONTROLE_ACTIF'), False)

    def test_seuil_decimal(self):
        self.assertEqual(get_parametre('SORTIE_SEUIL_VALIDATION'), Decimal('1000'))

    def test_code_inconnu(self):
        with self.assertRaises(ValidationError):
            get_parametre('INCONNU')

    def test_changement_de_valeur(self):
        Parametre.objects.filter(code='LOTS_ACTIVE').update(valeur='false')
        self.assertIs(get_parametre('LOTS_ACTIVE'), False)


class ParametreFormTests(TestCase):

    def form(self, code, valeur):
        parametre = Parametre.objects.get(code=code)
        return ParametreForm({'valeur': valeur}, instance=parametre)

    def test_booleen_accepte(self):
        self.assertTrue(self.form('LOTS_ACTIVE', 'false').is_valid())

    def test_booleen_refuse(self):
        self.assertFalse(self.form('LOTS_ACTIVE', 'peut-être').is_valid())

    def test_seuil_accepte(self):
        self.assertTrue(self.form('SORTIE_SEUIL_VALIDATION', '2500').is_valid())

    def test_seuil_texte_refuse(self):
        self.assertFalse(self.form('SORTIE_SEUIL_VALIDATION', 'abc').is_valid())

    def test_seuil_negatif_refuse(self):
        self.assertFalse(self.form('SORTIE_SEUIL_VALIDATION', '-5').is_valid())


class EcranConfigurationTests(TestCase):

    def setUp(self):
        self.url = reverse('configuration:liste')

        self.admin = User.objects.create_user('admin_test', password='x12345678')
        self.admin.groups.add(Group.objects.get(name='Administrateur'))

        self.magasinier = User.objects.create_user('magasinier_test', password='x12345678')
        self.magasinier.groups.add(Group.objects.get(name='Magasinier'))

    def test_administrateur_acces_autorise(self):
        self.client.login(username='admin_test', password='x12345678')
        self.assertEqual(self.client.get(self.url).status_code, 200)

    def test_magasinier_acces_refuse(self):
        self.client.login(username='magasinier_test', password='x12345678')
        self.assertNotEqual(self.client.get(self.url).status_code, 200)

    def test_anonyme_acces_refuse(self):
        self.assertNotEqual(self.client.get(self.url).status_code, 200)