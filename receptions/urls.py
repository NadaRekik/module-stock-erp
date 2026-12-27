from django.urls import path

from . import views

app_name = 'receptions'

urlpatterns = [
    path('', views.reception_liste, name='liste'),
    path('nouvelle/', views.reception_creer, name='creer'),
    path('<int:pk>/', views.reception_detail, name='detail'),
    path('<int:pk>/etape/', views.reception_etape, name='etape'),
    path('rangement/', views.rangement_liste, name='rangement_liste'),
    path('rangement/<int:pk>/', views.ranger_ligne, name='ranger'),
    path('derogations/<int:pk>/decider/', views.derogation_decider, name='derogation_decider'),
    path('emplacements/', views.emplacement_liste, name='emplacement_liste'),
    path('mouvements/', views.mouvement_liste, name='mouvement_liste'),
]
