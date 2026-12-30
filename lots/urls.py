from django.urls import path

from . import views

app_name = 'lots'

urlpatterns = [
    path('', views.lot_liste, name='liste'),
    path('alertes/', views.alertes_peremption, name='alertes'),
]