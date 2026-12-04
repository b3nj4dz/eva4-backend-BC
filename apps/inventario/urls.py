from django.urls import path
from . import views

app_name = 'inventario'

urlpatterns = [
    path('', views.equipo_lista, name='lista'),
    path('equipo/<slug:slug>/', views.equipo_detalle, name='detalle'),
    path('api-demo/', views.api_demo, name='api_demo'),
    path('gestion/', views.equipo_gestion, name='gestion'),
    path('gestion/nuevo/', views.equipo_crear, name='crear'),
    path('gestion/editar/<int:id>/', views.equipo_editar, name='editar'),
    path('gestion/eliminar/<int:id>/', views.equipo_eliminar, name='eliminar'),
    path('gestion/categorias/', views.categoria_gestion, name='categorias'),
    path('gestion/categorias/nueva/', views.categoria_crear, name='categoria_crear'),
    path('gestion/categorias/editar/<int:id>/', views.categoria_editar, name='categoria_editar'),
    path('gestion/categorias/eliminar/<int:id>/', views.categoria_eliminar, name='categoria_eliminar'),
]