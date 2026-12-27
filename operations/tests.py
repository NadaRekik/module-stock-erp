from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from articles.models import Article
from receptions.models import Emplacement, LigneReception, Reception, StockEmplacement
from sorties import services as sorties

from . import services
from .models import DemandeAchat, Inventaire, LigneInventaire, Seuil, Transfert


class OperationsTests(TestCase):
    def setUp(self):
        self.article = Article.objects.create(
            reference="T1", designation="Test", stock_actuel=10, seuil_minimum=5)
        self.a = Emplacement.objects.create(code="A", capacite=100)
        self.b = Emplacement.objects.create(code="B", capacite=100)
        StockEmplacement.objects.create(emplacement=self.a, article=self.article, quantite=10)

    def stock(self, emplacement):
        return emplacement.contenu.get().quantite

    def transfert(self, quantite):
        return Transfert.objects.create(
            article=self.article, source=self.a, destination=self.b, quantite=quantite)

    def compter(self, inventaire, quantite):
        inventaire.lignes.update(quantite_comptee=quantite)
        return services.terminer_comptage(inventaire)

    def test_inventaire_recomptage_une_seule_fois_puis_validation(self):
        inventaire = Inventaire.objects.create()
        self.assertEqual(services.generer_fiche(inventaire), 1)
        self.assertEqual(self.compter(inventaire, 8).statut, "RECOMPTAGE")
        self.assertEqual(self.compter(inventaire, 8).statut, "A_VALIDER")
        self.assertEqual(services.valider_ecarts(inventaire).statut, "CLOTURE")

    def test_inventaire_sans_ecart(self):
        inventaire = Inventaire.objects.create()
        services.generer_fiche(inventaire)
        self.assertEqual(self.compter(inventaire, 10).statut, "CLOTURE")

    def test_transfert_en_transit_puis_recu_avec_ecart(self):
        transfert = services.valider_transfert(self.transfert(4))
        self.assertEqual(self.stock(self.a), 6)
        transfert.quantite_recue = 3
        transfert.save()
        self.assertEqual(services.recevoir_transfert(transfert).statut, "NON_CONFORME")
        self.assertEqual(self.stock(self.b), 3)

    def test_transfert_bloque_pendant_inventaire(self):
        LigneInventaire.objects.create(
            inventaire=Inventaire.objects.create(), article=self.article, emplacement=self.a)
        with self.assertRaises(ValidationError):
            services.valider_transfert(self.transfert(1))

    def test_transfert_refuse_si_reserve(self):
        user = User.objects.create(username="u")
        sorties.creer_reservation(self.article, 8, user, timezone.now() + timedelta(days=1))
        with self.assertRaises(ValidationError):
            services.valider_transfert(self.transfert(3))

    def test_reappro_apres_sortie_jusqu_a_la_reception(self):
        user = User.objects.create(username="u")
        Seuil.objects.create(article=self.article, quantite_a_commander=20)
        sorties.confirmer_sortie(sorties.creer_sortie(self.article, 6, user))
        demande = DemandeAchat.objects.get()
        self.assertEqual(demande.statut, "PROPOSEE")
        with self.assertRaises(ValidationError):
            services.decider_proposition(demande, True)
        demande.fournisseur = "F"
        demande.date_livraison_prevue = timezone.localdate() - timedelta(days=1)
        demande.save()
        services.decider_proposition(demande, True)
        self.assertIsNotNone(services.relancer(demande).date_relance)
        reception = Reception.objects.create(
            fournisseur="F", numero_commande=f"DA-{demande.pk}", numero_avis="1",
            magasinier=user)
        LigneReception.objects.create(
            reception=reception, article=self.article,
            quantite_commandee=20, quantite_annoncee=20)
        reception.statut, reception.numero_bon = "RECUE", "BR-1"
        reception.date_reception = timezone.now()
        reception.save()
        demande.refresh_from_db()
        self.assertEqual(demande.statut, "RECUE")

    def test_pages_web(self):
        self.client.force_login(User.objects.create_superuser("chef", "c@c.tn", "x"))
        for nom in ("inventaires", "transferts", "transfert_creer", "reappro"):
            self.assertEqual(self.client.get(reverse(f"operations:{nom}")).status_code, 200)

        inventaire = Inventaire.objects.create()
        url = reverse("operations:inventaire", args=[inventaire.pk])
        self.client.post(url, {"action": "generer"})
        ligne = inventaire.lignes.get()
        donnees = {
            "lignes-TOTAL_FORMS": "2", "lignes-INITIAL_FORMS": "1",
            "lignes-0-id": ligne.pk, "lignes-0-article": self.article.pk,
            "lignes-0-emplacement": self.a.pk, "lignes-0-quantite_comptee": "10",
            "action": "terminer",
        }
        self.assertContains(self.client.get(url), "Terminer le comptage")
        self.client.post(url, donnees)
        inventaire.refresh_from_db()
        self.assertEqual(inventaire.statut, "CLOTURE")
        self.assertEqual(self.client.get(url).status_code, 200)

        transfert = self.transfert(4)
        url = reverse("operations:transfert", args=[transfert.pk])
        self.client.post(url, {"action": "valider", "quantite": "50"})
        transfert.refresh_from_db()
        self.assertEqual((transfert.statut, transfert.quantite), ("A_VALIDER", 4))
        self.client.post(url, {"action": "valider", "quantite": "4"})
        self.client.post(url, {"action": "recevoir", "quantite_recue": "4"})
        self.assertEqual(self.stock(self.b), 4)

        demande = DemandeAchat.objects.create(article=self.article, quantite=5)
        url = reverse("operations:demande", args=[demande.pk])
        self.assertContains(self.client.get(url), "Valider et envoyer")
        self.client.post(url, {"action": "valider", "quantite": "5", "fournisseur": "F",
                               "date_livraison_prevue": "2030-01-01"})
        demande.refresh_from_db()
        self.assertEqual(demande.statut, "COMMANDEE")

    def test_pages_protegees(self):
        self.client.force_login(User.objects.create(username="simple"))
        self.assertEqual(self.client.get(reverse("operations:transferts")).status_code, 403)

    def test_tableau_de_bord_historique_et_demo(self):
        from django.core.management import call_command
        chef = User.objects.create_superuser("chef", "c@c.tn", "x")
        self.client.force_login(chef)
        transfert = self.transfert(2)
        url = reverse("operations:transfert", args=[transfert.pk])
        self.client.post(url, {"action": "valider", "quantite": "2"})
        self.assertContains(self.client.get(url), "Transfert envoyé")
        self.assertContains(self.client.get(reverse("operations:tableau_de_bord")), "en transit")

        call_command("demo", verbosity=0)
        demo = Article.objects.get(reference="DEMO-1")
        sorties.confirmer_sortie(sorties.creer_sortie(demo, 35, chef))
        self.assertEqual(DemandeAchat.objects.get(article=demo).quantite, 100)
