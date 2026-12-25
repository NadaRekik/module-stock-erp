from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ArticleForm
from .models import Article
from .permissions import est_responsable, responsable_requis
from .services import enregistrer_article


@login_required
def article_liste(request):
    recherche = request.GET.get('q', '').strip()
    articles = Article.objects.all()
    if recherche:
        articles = articles.filter(
            Q(reference__icontains=recherche)
            | Q(designation__icontains=recherche)
            | Q(categorie__icontains=recherche)
        )
    return render(request, 'articles/liste.html', {
        'articles': articles,
        'recherche': recherche,
        'est_responsable': est_responsable(request.user),
    })


@login_required
def article_detail(request, pk):
    article = get_object_or_404(Article, pk=pk)
    return render(request, 'articles/detail.html', {
        'article': article,
        'historique': article.historique.select_related('utilisateur'),
        'est_responsable': est_responsable(request.user),
    })


def _formulaire(request, article, titre):
    form = ArticleForm(request.POST or None, instance=article)
    if request.method == 'POST' and form.is_valid():
        article = enregistrer_article(form.save(commit=False), request.user)
        messages.success(request, f"Article {article.reference} enregistré.")
        return redirect('articles:detail', pk=article.pk)
    return render(request, 'articles/formulaire.html', {'form': form, 'titre': titre})


@responsable_requis
def article_creer(request):
    return _formulaire(request, None, "Nouvel article")


@responsable_requis
def article_modifier(request, pk):
    article = get_object_or_404(Article, pk=pk)
    return _formulaire(request, article, f"Modifier {article.reference}")
