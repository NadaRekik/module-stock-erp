from django.db import migrations
from django.db.models import F


def remplir(apps, schema_editor):
    """Complète les lignes créées avant l'ajout des deux champs d'unicité."""
    StockEmplacement = apps.get_model('receptions', 'StockEmplacement')
    StockEmplacement.objects.filter(lot__isnull=False).update(cle_lot=F('lot'))
    Derogation = apps.get_model('receptions', 'DerogationCapacite')
    Derogation.objects.filter(statut='EN_ATTENTE').update(ligne_en_attente=F('ligne'))


class Migration(migrations.Migration):

    dependencies = [
        ('receptions', '0002_champs_unicite'),
    ]

    operations = [
        migrations.RunPython(remplir, migrations.RunPython.noop),
    ]
