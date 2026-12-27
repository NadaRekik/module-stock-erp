"""Réagit aux processus des autres modules sans modifier leur code."""
from django.db.models.signals import post_save
from django.dispatch import receiver

from receptions.models import Reception
from sorties.models import Sortie

from .models import DemandeAchat
from .services import proposer_reappro


@receiver(post_save, sender=Sortie)
def apres_sortie(sender, instance, **kwargs):
    if instance.statut == "CONFIRMEE":
        proposer_reappro(instance.article)


@receiver(post_save, sender=Reception)
def apres_reception(sender, instance, **kwargs):
    # La réception porte le numéro de la demande, par exemple DA-12.
    numero = instance.numero_commande.strip().upper()
    if instance.statut in ("RECUE", "RANGEE") and numero.startswith("DA-") and numero[3:].isdigit():
        DemandeAchat.objects.filter(
            pk=int(numero[3:]), statut="COMMANDEE",
            article__in=instance.lignes.values("article"),
        ).update(statut="RECUE")
