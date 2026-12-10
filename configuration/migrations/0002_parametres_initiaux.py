from django.db import migrations


def creer_parametres(apps, schema_editor):
    Parametre = apps.get_model('configuration', 'Parametre')
    initiaux = [
        ('LOTS_ACTIVE', 'true', 'bool', 'Active la gestion des lots'),
        ('QUALITE_CONTROLE_ACTIF', 'false', 'bool', 'Active le contrôle qualité à la réception'),
        ('SORTIE_SEUIL_VALIDATION', '1000', 'decimal', 'Seuil au-delà duquel une sortie doit être validée par un admin'),
        ('AJUSTEMENT_SEUIL_VALIDATION', '500', 'decimal', 'Seuil au-delà duquel un ajustement doit être validé par un admin'),
    ]
    for code, valeur, type_valeur, description in initiaux:
        Parametre.objects.get_or_create(
            code=code,
            defaults={'valeur': valeur, 'type_valeur': type_valeur, 'description': description},
        )


class Migration(migrations.Migration):

    dependencies = [
        ('configuration', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(creer_parametres, migrations.RunPython.noop),
    ]