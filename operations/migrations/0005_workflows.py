from django.db import migrations, models


def reprendre_donnees(apps, schema_editor):
    apps.get_model("operations", "Inventaire").objects.filter(valide=True).update(statut="CLOTURE")
    apps.get_model("operations", "DemandeAchat").objects.filter(traitee=True).update(statut="RECUE")
    # Les transferts existants ont déjà déplacé le stock.
    apps.get_model("operations", "Transfert").objects.update(statut="TERMINE")
    apps.get_model("configuration", "Parametre").objects.get_or_create(
        code="INVENTAIRE_SEUIL_ECART",
        defaults={"valeur": "2", "type_valeur": "decimal",
                  "description": "Écart d'inventaire (en %) qui impose un recomptage"})


class Migration(migrations.Migration):

    dependencies = [
        ("operations", "0004_transfert_emplacements_receptions"),
        ("configuration", "0005_contraintes"),
    ]

    operations = [
        migrations.AddField("inventaire", "statut", models.CharField(
            choices=[("EN_COURS", "Comptage en cours"), ("RECOMPTAGE", "À recompter"),
                     ("A_VALIDER", "À valider par le responsable"), ("CLOTURE", "Clôturé")],
            default="EN_COURS", max_length=12)),
        migrations.AddField("demandeachat", "statut", models.CharField(
            choices=[("PROPOSEE", "Proposition à valider"), ("REFUSEE", "Proposition refusée"),
                     ("COMMANDEE", "Envoyée au fournisseur"), ("RECUE", "Reçue")],
            default="PROPOSEE", max_length=10)),
        migrations.AddField("transfert", "statut", models.CharField(
            choices=[("A_VALIDER", "À valider"), ("EN_TRANSIT", "En transit"),
                     ("TERMINE", "Terminé"), ("NON_CONFORME", "Reçu avec écart"),
                     ("ANNULE", "Annulé")],
            default="A_VALIDER", max_length=12)),
        migrations.RunPython(reprendre_donnees, migrations.RunPython.noop),
    ]
