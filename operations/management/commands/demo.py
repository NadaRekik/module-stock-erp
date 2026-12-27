from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from articles.models import Article
from operations.models import Seuil
from receptions import services as stock
from receptions.models import Emplacement


class Command(BaseCommand):
    help = "Crée un article et deux emplacements pour la démonstration."

    @transaction.atomic
    def handle(self, *args, **options):
        utilisateur = User.objects.filter(is_superuser=True).first()
        if utilisateur is None:
            raise CommandError("Créez d'abord un compte avec createsuperuser.")
        numero = 1
        while Article.objects.filter(reference=f"DEMO-{numero}").exists():
            numero += 1
        article = Article.objects.create(
            reference=f"DEMO-{numero}", designation="Article de démonstration",
            seuil_minimum=20)
        depot = Emplacement.objects.create(code=f"DEPOT-{numero}", capacite=500)
        magasin = Emplacement.objects.create(code=f"MAGASIN-{numero}", capacite=500)
        stock.entrer_en_stock(article, 50, utilisateur, reference="DEMO")
        stock.ranger(article, 50, depot, utilisateur, reference="DEMO")
        Seuil.objects.create(article=article, quantite_a_commander=100)
        self.stdout.write(
            f"Prêt : {article.reference} (50 unités) dans {depot.code}, {magasin.code} vide.")
