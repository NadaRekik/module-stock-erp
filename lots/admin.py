from django.contrib import admin

from .models import Lot


@admin.register(Lot)
class LotAdmin(admin.ModelAdmin):
    list_display = ('article', 'numero_lot', 'date_peremption', 'quantite')
    list_filter = ('date_peremption',)
    search_fields = ('numero_lot', 'article__reference', 'article__designation')