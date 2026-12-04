from django.contrib import admin
from .models import CategoriaEquipo, EquipoInformatico

admin.site.site_header = 'TechRental & Build | Administración'
admin.site.site_title = 'TechRental & Build'
admin.site.index_title = 'Gestión del negocio'


@admin.register(CategoriaEquipo)
class CategoriaEquipoAdmin(admin.ModelAdmin):
    list_display = ('nombre', 'slug', 'descripcion')
    search_fields = ('nombre', 'descripcion')
    prepopulated_fields = {'slug': ('nombre',)}
    fieldsets = (
        ('Información de la categoría', {
            'fields': ('nombre', 'slug', 'descripcion', 'activo'),
        }),
    )


@admin.register(EquipoInformatico)
class EquipoInformaticoAdmin(admin.ModelAdmin):
    list_display = ('codigo_sku', 'nombre', 'categoria', 'tarifa_diaria', 'precio_venta', 'stock', 'estado', 'activo')
    list_filter = ('categoria', 'estado', 'activo', 'destacado')
    search_fields = ('codigo_sku', 'nombre', 'especificaciones')
    list_editable = ('tarifa_diaria', 'precio_venta', 'stock', 'estado', 'activo')
    prepopulated_fields = {'slug': ('codigo_sku', 'nombre')}
    readonly_fields = ('fecha_creacion', 'fecha_actualizacion')
    fieldsets = (
        ('Identificación del equipo', {
            'fields': ('codigo_sku', 'nombre', 'slug', 'categoria', 'especificaciones'),
        }),
        ('Precios y garantía', {
            'fields': ('tarifa_diaria', 'precio_venta', 'monto_garantia'),
        }),
        ('Inventario y publicación', {
            'fields': ('stock', 'estado', 'activo', 'destacado'),
        }),
        ('Fotografía', {
            'fields': ('imagen',),
        }),
        ('Fechas de registro', {
            'fields': ('fecha_creacion', 'fecha_actualizacion'),
            'classes': ('collapse',),
        }),
    )