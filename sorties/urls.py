from django.urls import path

from . import views

app_name = 'sorties'

urlpatterns = [
    path('reservations/', views.reservation_liste, name='reservation_liste'),
    path('reservations/nouvelle/', views.reservation_creer, name='reservation_creer'),
    path('reservations/<int:pk>/annuler/', views.reservation_annuler, name='reservation_annuler'),
]