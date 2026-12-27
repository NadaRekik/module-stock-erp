from django.urls import path

from . import views

app_name = "operations"

urlpatterns = [
    path("", views.tableau_de_bord, name="tableau_de_bord"),
    path("inventaires/", views.inventaire_liste, name="inventaires"),
    path("inventaires/<int:pk>/", views.inventaire_detail, name="inventaire"),
    path("transferts/", views.transfert_liste, name="transferts"),
    path("transferts/nouveau/", views.transfert_creer, name="transfert_creer"),
    path("transferts/<int:pk>/", views.transfert_detail, name="transfert"),
    path("reappro/", views.reappro_liste, name="reappro"),
    path("reappro/<int:pk>/", views.demande_detail, name="demande"),
]
