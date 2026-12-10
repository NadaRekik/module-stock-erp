from django.contrib import admin
from .models import Parametre


@admin.register(Parametre)
class ParametreAdmin(admin.ModelAdmin):
    list_display = ('code', 'valeur', 'type_valeur', 'description')