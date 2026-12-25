from django.contrib import admin

from .models import Article, HistoriqueArticle
from .services import enregistrer_article


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ('reference', 'designation', 'categorie', 'unite', 'stock_actuel', 'seuil_minimum')
    list_filter = ('categorie', 'unite')
    search_fields = ('reference', 'designation')
    readonly_fields = ('stock_actuel',)

    def save_model(self, request, obj, form, change):
        enregistrer_article(obj, request.user)


@admin.register(HistoriqueArticle)
class HistoriqueArticleAdmin(admin.ModelAdmin):
    list_display = ('article', 'champ', 'ancienne_valeur', 'nouvelle_valeur', 'utilisateur', 'date')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
