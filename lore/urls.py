from django.urls import path
from . import views

urlpatterns = [
    path('universes/', views.universe_list, name='universe_list'),
    path('universes/new/', views.universe_create, name='universe_create'),
    path('universes/<int:pk>/', views.universe_detail, name='universe_detail'),
    path('universes/<int:pk>/edit/', views.universe_update, name='universe_update'),
    path('universes/<int:pk>/delete/', views.universe_delete, name='universe_delete'),
    path('universes/<int:universe_pk>/add-module/', views.universe_add_module, name='universe_add_module'),
    path('universes/<int:universe_pk>/enable/<str:module_name>/', views.universe_enable_module, name='universe_enable_module'),
    path('universes/<int:universe_pk>/custom-categories/new/', views.custom_category_create, name='custom_category_create'),
    path('custom-categories/<int:pk>/delete/', views.custom_category_delete, name='custom_category_delete'),
    path('universes/<int:universe_pk>/modules/<str:module_name>/remove/', views.remove_optional_module, name='remove_optional_module'),
    path('custom-categories/<int:category_pk>/entries/new/', views.custom_entry_create, name='custom_entry_create'),
    path('custom-entries/<int:pk>/', views.custom_entry_detail, name='custom_entry_detail'),
    path('custom-entries/<int:pk>/edit/', views.custom_entry_update, name='custom_entry_update'),
    path('custom-entries/<int:pk>/delete/', views.custom_entry_delete, name='custom_entry_delete'),
    path('universes/<int:universe_pk>/characters/new/', views.character_create, name='character_create'),
    path('characters/<int:pk>/', views.character_detail, name='character_detail'),
    path('characters/<int:pk>/edit/', views.character_update, name='character_update'),
    path('characters/<int:pk>/delete/', views.character_delete, name='character_delete'),
    path('universes/<int:universe_pk>/<str:entity_type>/new/', views.entity_create, name='entity_create'),
    path('lore/<str:entity_type>/<int:pk>/', views.entity_detail, name='entity_detail'),
    path('lore/<str:entity_type>/<int:pk>/edit/', views.entity_update, name='entity_update'),
    path('lore/<str:entity_type>/<int:pk>/delete/', views.entity_delete, name='entity_delete'),
]