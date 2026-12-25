from django.db import transaction

from .models import Article, HistoriqueArticle

CHAMPS_FICHE = ['reference', 'designation', 'categorie', 'unite', 'seuil_minimum']


@transaction.atomic
def enregistrer_article(article, utilisateur):
    """Enregistre la fiche puis historise chaque champ modifié (BPMN Gestion des articles)."""
    creation = article.pk is None
    if creation:
        article.save()
        HistoriqueArticle.objects.create(
            article=article, champ='Création',
            nouvelle_valeur=article.reference, utilisateur=utilisateur,
        )
        return article

    ancien = Article.objects.select_for_update().get(pk=article.pk)
    modifies = [c for c in CHAMPS_FICHE if getattr(ancien, c) != getattr(article, c)]
    if modifies:
        # update_fields : ne jamais écraser stock_actuel avec une valeur périmée.
        article.save(update_fields=modifies)
        HistoriqueArticle.objects.bulk_create([
            HistoriqueArticle(
                article=article,
                champ=Article._meta.get_field(c).verbose_name,
                ancienne_valeur=str(getattr(ancien, c)),
                nouvelle_valeur=str(getattr(article, c)),
                utilisateur=utilisateur,
            )
            for c in modifies
        ])
    return article
