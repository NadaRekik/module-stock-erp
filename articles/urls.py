from django.urls import path

from . import views

app_name = 'articles'

urlpatterns = [
    path('', views.article_liste, name='liste'),
    path('nouveau/', views.article_creer, name='creer'),
    path('<int:pk>/', views.article_detail, name='detail'),
    path('<int:pk>/modifier/', views.article_modifier, name='modifier'),
]
