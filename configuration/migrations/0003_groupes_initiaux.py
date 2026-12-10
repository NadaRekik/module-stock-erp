from django.db import migrations


def creer_groupes(apps, schema_editor):
    Group = apps.get_model('auth', 'Group')
    for nom in ('Administrateur', 'Magasinier'):
        Group.objects.get_or_create(name=nom)


class Migration(migrations.Migration):

    dependencies = [
        ('auth', '0012_alter_user_first_name_max_length'),
        ('configuration', '0002_parametres_initiaux'),
    ]

    operations = [
        migrations.RunPython(creer_groupes, migrations.RunPython.noop),
    ]