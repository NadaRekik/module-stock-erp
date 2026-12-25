from django.urls import path

from . import views

app_name = 'sorties'

urlpatterns = [
    path('reservations/', views.reservation_liste, name='reservation_liste'),
    path('reservations/nouvelle/', views.reservation_creer, name='reservation_creer'),
    path('reservations/<int:pk>/annuler/', views.reservation_annuler, name='reservation_annuler'),
    path('', views.sortie_liste, name='sortie_liste'),
    path('nouvelle/', views.sortie_creer, name='sortie_creer'),
    path('<int:pk>/bon/', views.sortie_bon, name='sortie_bon'),
    path('<int:pk>/confirmer/', views.sortie_confirmer, name='sortie_confirmer'),
    path('<int:pk>/approuver/', views.sortie_valider, {'decision': 'approuver'}, name='sortie_approuver'),
    path('<int:pk>/refuser/', views.sortie_valider, {'decision': 'refuser'}, name='sortie_refuser'),
    path('retours/', views.retour_liste, name='retour_liste'),
    path('retours/nouveau/', views.retour_creer, name='retour_creer'),
    path('retours/<int:pk>/decision/<str:decision>/', views.retour_decider, name='retour_decider'),
    path('retours/<int:pk>/controle/<str:etat>/', views.retour_controler, name='retour_controler'),
]
