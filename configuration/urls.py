from django.urls import path

from . import views

app_name = 'configuration'

urlpatterns = [
    path('', views.liste_parametres, name='liste'),
    path('<int:pk>/modifier/', views.modifier_parametre, name='modifier'),
]