from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, ProtectedError, Q
from django.views.decorators.http import require_http_methods
from rest_framework import status, viewsets
from rest_framework.response import Response
from .models import CategoriaEquipo, EquipoInformatico
from .forms import CategoriaEquipoForm, EquipoInformaticoForm
from .api_permissions import InventarioModelPermissions
from .serializers import CategoriaEquipoSerializer, EquipoInformaticoSerializer


def _es_staff(user):
    return user.is_staff


# 1. Catálogo Público de Equipos
def equipo_lista(request):
    categoria_slug = request.GET.get('categoria', None)
    query = request.GET.get('q', '').strip()
    orden = request.GET.get('orden', 'recientes')

    equipos_qs = EquipoInformatico.objects.filter(activo=True).select_related('categoria')

    if categoria_slug:
        equipos_qs = equipos_qs.filter(categoria__slug=categoria_slug)

    if query:
        equipos_qs = equipos_qs.filter(
            Q(nombre__icontains=query) |
            Q(codigo_sku__icontains=query) |
            Q(especificaciones__icontains=query)
        )

    if orden == 'precio_asc':
        equipos_qs = equipos_qs.order_by('tarifa_diaria')
    elif orden == 'precio_desc':
        equipos_qs = equipos_qs.order_by('-tarifa_diaria')
    elif orden == 'nombre_asc':
        equipos_qs = equipos_qs.order_by('nombre')
    else:
        equipos_qs = equipos_qs.order_by('-fecha_creacion')

    paginator = Paginator(equipos_qs, 6)
    page_number = request.GET.get('page')
    equipos_paginados = paginator.get_page(page_number)

    categorias = CategoriaEquipo.objects.annotate(total_equipos=Count('equipos'))

    return render(request, 'inventario/equipo_lista.html', {
        'equipos': equipos_paginados,
        'categorias': categorias,
        'categoria_seleccionada': categoria_slug,
        'query_actual': query,
        'orden_actual': orden,
        'total_resultados': paginator.count,
    })


# 2. Detalle del Equipo
def equipo_detalle(request, slug):
    equipo = get_object_or_404(EquipoInformatico, slug=slug, activo=True)
    relacionados = EquipoInformatico.objects.filter(
        categoria=equipo.categoria, 
        activo=True
    ).exclude(id=equipo.id)[:3]

    return render(request, 'inventario/equipo_detalle.html', {
        'equipo': equipo,
        'relacionados': relacionados
    })


def api_demo(request):
    return render(request, 'inventario/api_demo.html')


# 3. Vista Administrativa: Gestión del Inventario
@user_passes_test(_es_staff, login_url='usuarios:login')
def equipo_gestion(request):
    equipos = EquipoInformatico.objects.select_related('categoria').order_by('-fecha_creacion')
    return render(request, 'inventario/equipo_gestion.html', {'equipos': equipos})


@user_passes_test(_es_staff, login_url='usuarios:login')
def categoria_gestion(request):
    categorias = CategoriaEquipo.objects.annotate(total_equipos=Count('equipos'))
    return render(request, 'inventario/categoria_gestion.html', {'categorias': categorias})


@user_passes_test(_es_staff, login_url='usuarios:login')
def categoria_crear(request):
    form = CategoriaEquipoForm(
        request.POST if request.method == 'POST' else None
    )
    if request.method == 'POST' and form.is_valid():
        categoria = form.save()
        messages.success(request, f"Categoría '{categoria.nombre}' creada correctamente.")
        return redirect('inventario:categorias')
    return render(request, 'inventario/categoria_form.html', {'form': form})


@user_passes_test(_es_staff, login_url='usuarios:login')
def categoria_editar(request, id):
    categoria = get_object_or_404(CategoriaEquipo, id=id)
    form = CategoriaEquipoForm(
        request.POST if request.method == 'POST' else None,
        instance=categoria,
    )
    if request.method == 'POST' and form.is_valid():
        categoria = form.save()
        messages.success(request, f"Categoría '{categoria.nombre}' actualizada correctamente.")
        return redirect('inventario:categorias')
    return render(request, 'inventario/categoria_form.html', {
        'form': form,
        'categoria': categoria,
    })


@user_passes_test(_es_staff, login_url='usuarios:login')
@require_http_methods(['GET', 'POST'])
def categoria_eliminar(request, id):
    categoria = get_object_or_404(CategoriaEquipo, id=id)
    if request.method == 'POST':
        try:
            with transaction.atomic():
                categoria.delete()
        except ProtectedError:
            messages.error(
                request,
                "No se puede eliminar esta categoría porque tiene equipos asociados.",
            )
        else:
            messages.success(request, f"Categoría '{categoria.nombre}' eliminada.")
        return redirect('inventario:categorias')
    return render(request, 'inventario/confirmar_eliminacion.html', {
        'objeto': categoria,
        'tipo': 'la categoría',
        'cancel_url': 'inventario:categorias',
    })


# 4. Crear Equipo
@user_passes_test(_es_staff, login_url='usuarios:login')
def equipo_crear(request):
    if request.method == 'POST':
        form = EquipoInformaticoForm(request.POST, request.FILES)
        if form.is_valid():
            equipo = form.save()
            messages.success(request, f"Equipo '{equipo.nombre}' creado exitosamente.")
            return redirect('inventario:gestion')
    else:
        form = EquipoInformaticoForm()

    return render(request, 'inventario/equipo_form.html', {'form': form})


# 5. Editar Equipo
@user_passes_test(_es_staff, login_url='usuarios:login')
def equipo_editar(request, id):
    equipo = get_object_or_404(EquipoInformatico, id=id)
    if request.method == 'POST':
        form = EquipoInformaticoForm(request.POST, request.FILES, instance=equipo)
        if form.is_valid():
            form.save()
            messages.success(request, f"Equipo '{equipo.nombre}' actualizado correctamente.")
            return redirect('inventario:gestion')
    else:
        form = EquipoInformaticoForm(instance=equipo)

    return render(request, 'inventario/equipo_form.html', {'form': form, 'equipo': equipo})


# 6. Eliminar Equipo (Baja lógica)
@user_passes_test(_es_staff, login_url='usuarios:login')
@require_http_methods(['GET', 'POST'])
def equipo_eliminar(request, id):
    equipo = get_object_or_404(EquipoInformatico, id=id)
    if request.method == 'POST':
        equipo.activo = False
        equipo.save(update_fields=('activo',))
        messages.warning(request, f"Equipo '{equipo.nombre}' dado de baja del catálogo.")
        return redirect('inventario:gestion')
    return render(request, 'inventario/confirmar_eliminacion.html', {
        'objeto': equipo,
        'tipo': 'el equipo',
        'cancel_url': 'inventario:gestion',
    })


class CategoriaEquipoViewSet(viewsets.ModelViewSet):
    queryset = CategoriaEquipo.objects.all()
    serializer_class = CategoriaEquipoSerializer
    permission_classes = (InventarioModelPermissions,)

    def destroy(self, request, *args, **kwargs):
        categoria = self.get_object()
        try:
            self.perform_destroy(categoria)
        except ProtectedError:
            return Response(
                {'detail': 'No se puede eliminar una categoría que tiene equipos asociados.'},
                status=status.HTTP_409_CONFLICT,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


class EquipoInformaticoViewSet(viewsets.ModelViewSet):
    queryset = EquipoInformatico.objects.select_related('categoria').all()
    serializer_class = EquipoInformaticoSerializer
    permission_classes = (InventarioModelPermissions,)

    def perform_destroy(self, instance):
        instance.activo = False
        instance.save(update_fields=('activo',))