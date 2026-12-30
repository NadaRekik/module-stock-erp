from django.urls import path

from . import views

app_name = 'lots'

urlpatterns = [
    path('', views.lot_liste, name='liste'),
    path('alertes/', views.alertes_peremption, name='alertes'),
    path('ajustements/', views.ajustement_liste, name='ajustements'),
    path('ajustements/nouveau/', views.ajustement_creer, name='ajustement_creer'),
    path('ajustements/<int:pk>/decider/', views.ajustement_decider, name='ajustement_decider'),
]