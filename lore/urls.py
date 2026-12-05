from django.urls import path
from . import views

urlpatterns = [
    path('universes/', views.universe_list, name='universe_list'),
    path('universes/new/', views.universe_create, name='universe_create'),
    path('universes/<int:pk>/', views.universe_detail, name='universe_detail'),
    path('universes/<int:pk>/edit/', views.universe_update, name='universe_update'),
    path('universes/<int:pk>/delete/', views.universe_delete, name='universe_delete'),
    path('universes/<int:universe_pk>/characters/new/', views.character_create, name='character_create'),
    path('characters/<int:pk>/', views.character_detail, name='character_detail'),
    path('characters/<int:pk>/edit/', views.character_update, name='character_update'),
    path('characters/<int:pk>/delete/', views.character_delete, name='character_delete'),
    path('universes/<int:universe_pk>/<str:entity_type>/new/', views.entity_create, name='entity_create'),
    path('lore/<str:entity_type>/<int:pk>/', views.entity_detail, name='entity_detail'),
    path('lore/<str:entity_type>/<int:pk>/edit/', views.entity_update, name='entity_update'),
    path('lore/<str:entity_type>/<int:pk>/delete/', views.entity_delete, name='entity_delete'),
]