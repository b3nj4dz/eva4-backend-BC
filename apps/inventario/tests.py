from io import StringIO

from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import Group, Permission, User
from django.core.management import call_command
from rest_framework import status
from rest_framework.test import APIClient

from .forms import CategoriaEquipoForm, EquipoInformaticoForm
from .models import CategoriaEquipo, EquipoInformatico


class EstadoEquipoTests(TestCase):
    def setUp(self):
        categoria = CategoriaEquipo.objects.create(nombre="Computadores")
        self.equipo = EquipoInformatico.objects.create(
            codigo_sku="PC-TEST",
            nombre="PC de prueba",
            categoria=categoria,
            especificaciones="Equipo de prueba",
            tarifa_diaria=1000,
            precio_venta=100000,
            monto_garantia=5000,
            stock=1,
            estado="NO_DISPONIBLE",
        )

    def test_formulario_ofrece_solo_disponible_y_no_disponible(self):
        choices = list(EquipoInformaticoForm().fields["estado"].choices)

        self.assertEqual(
            choices,
            [("DISPONIBLE", "Disponible"), ("NO_DISPONIBLE", "No disponible")],
        )

    def test_ficha_muestra_estado_no_disponible(self):
        response = self.client.get(
            reverse("inventario:detalle", args=[self.equipo.slug])
        )

        self.assertContains(response, "Estado: No disponible")
        self.assertContains(response, "Stock: 0 un.")
        self.assertContains(response, "Este equipo no está disponible")
        self.assertNotContains(response, "Comprar Equipo Directo")
        self.assertNotContains(response, "Cotizar Arriendo por Días")

    def test_equipo_no_disponible_guarda_stock_cero(self):
        self.equipo.refresh_from_db()

        self.assertEqual(self.equipo.stock, 0)

    def test_stock_cero_actualiza_estado_a_no_disponible(self):
        self.equipo.estado = "DISPONIBLE"
        self.equipo.stock = 0
        self.equipo.save()

        self.assertEqual(self.equipo.estado, "NO_DISPONIBLE")

    def test_catalogo_muestra_no_disponible_en_vez_de_stock_cero(self):
        response = self.client.get(reverse("inventario:lista"))

        self.assertContains(response, "No disponible")
        self.assertNotContains(response, "Stock: 0 un.")

    def test_formulario_rechaza_un_sku_duplicado(self):
        form = EquipoInformaticoForm(data={
            "codigo_sku": "pc-test",
            "nombre": "Otro equipo",
            "categoria": self.equipo.categoria_id,
            "especificaciones": "Equipo duplicado",
            "tarifa_diaria": 1000,
            "precio_venta": 100000,
            "monto_garantia": 5000,
            "stock": 1,
            "estado": "DISPONIBLE",
        })

        self.assertFalse(form.is_valid())
        self.assertIn("codigo_sku", form.errors)

    def test_baja_de_equipo_requiere_confirmacion_post(self):
        usuario = User.objects.create_user(username="staff", is_staff=True)
        self.client.force_login(usuario)
        url = reverse("inventario:eliminar", args=[self.equipo.pk])

        response = self.client.get(url)
        self.equipo.refresh_from_db()
        self.assertContains(response, "Confirmar acción")
        self.assertTrue(self.equipo.activo)

        response = self.client.post(url)
        self.equipo.refresh_from_db()
        self.assertRedirects(response, reverse("inventario:gestion"))
        self.assertFalse(self.equipo.activo)


class CategoriaEquipoCrudTests(TestCase):
    def setUp(self):
        usuario = User.objects.create_user(username="staff", is_staff=True)
        self.client.force_login(usuario)

    def test_categoria_se_puede_crear_editar_y_eliminar(self):
        url_crear = reverse("inventario:categoria_crear")
        response = self.client.post(url_crear, {
            "nombre": "Servidores",
            "descripcion": "Infraestructura empresarial",
            "activo": "on",
        })
        self.assertRedirects(response, reverse("inventario:categorias"))
        categoria = CategoriaEquipo.objects.get(nombre="Servidores")

        response = self.client.post(
            reverse("inventario:categoria_editar", args=[categoria.pk]),
            {
                "nombre": "Servidores y redes",
                "descripcion": "Infraestructura TI",
                "activo": "on",
            },
        )
        self.assertRedirects(response, reverse("inventario:categorias"))
        categoria.refresh_from_db()
        self.assertEqual(categoria.nombre, "Servidores y redes")

        url_eliminar = reverse("inventario:categoria_eliminar", args=[categoria.pk])
        self.assertContains(self.client.get(url_eliminar), "Confirmar acción")
        response = self.client.post(url_eliminar)
        self.assertRedirects(response, reverse("inventario:categorias"))
        self.assertFalse(CategoriaEquipo.objects.filter(pk=categoria.pk).exists())

    def test_categoria_asociada_a_equipo_no_se_puede_eliminar(self):
        categoria = CategoriaEquipo.objects.create(nombre="Laptops")
        EquipoInformatico.objects.create(
            codigo_sku="LAP-TEST",
            nombre="Laptop de prueba",
            categoria=categoria,
            especificaciones="Equipo asociado",
            tarifa_diaria=1000,
            precio_venta=100000,
            monto_garantia=5000,
            stock=1,
        )

        response = self.client.post(
            reverse("inventario:categoria_eliminar", args=[categoria.pk])
        )

        self.assertRedirects(response, reverse("inventario:categorias"))
        self.assertTrue(CategoriaEquipo.objects.filter(pk=categoria.pk).exists())


class PoblarDatosPermisosTests(TestCase):
    def test_cliente_de_prueba_recibe_un_grupo_de_solo_lectura(self):
        call_command("poblar_datos", stdout=StringIO())

        cliente = User.objects.get(username="cliente_test")
        grupo = Group.objects.get(name="Consulta API Inventario")
        permisos = set(grupo.permissions.values_list("codename", flat=True))

        self.assertFalse(cliente.is_staff)
        self.assertFalse(cliente.is_superuser)
        self.assertIn(grupo, cliente.groups.all())
        self.assertSetEqual(
            permisos,
            {"view_categoriaequipo", "view_equipoinformatico"},
        )

        call_command("poblar_datos", stdout=StringIO())
        self.assertEqual(cliente.groups.filter(pk=grupo.pk).count(), 1)


class InventarioApiCrudTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            username="api-admin",
            email="api-admin@example.com",
            password="SecureTestPass123!",
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.admin)
        self.categoria = CategoriaEquipo.objects.create(nombre="API Computadores")

    def test_api_permite_crud_de_categorias(self):
        url_lista = reverse("api-categoria-list")
        response = self.client.get(url_lista)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        response = self.client.post(url_lista, {
            "nombre": "API Servidores",
            "descripcion": "Categoría creada por API",
            "activo": True,
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        categoria_id = response.data["id"]
        url_detalle = reverse("api-categoria-detail", args=[categoria_id])

        response = self.client.patch(
            url_detalle,
            {"descripcion": "Descripción actualizada"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["descripcion"], "Descripción actualizada")

        response = self.client.delete(url_detalle)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(CategoriaEquipo.objects.filter(pk=categoria_id).exists())

    def test_api_permite_crud_de_equipos_con_baja_logica(self):
        url_lista = reverse("api-equipo-list")
        response = self.client.post(url_lista, {
            "codigo_sku": "API-PC-1",
            "nombre": "Equipo API",
            "categoria": self.categoria.pk,
            "especificaciones": "Equipo para prueba CRUD",
            "tarifa_diaria": "15000",
            "precio_venta": "500000",
            "monto_garantia": "25000",
            "stock": 2,
            "estado": "DISPONIBLE",
            "destacado": False,
            "activo": True,
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        equipo_id = response.data["id"]
        url_detalle = reverse("api-equipo-detail", args=[equipo_id])

        response = self.client.get(url_detalle)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["categoria"], self.categoria.pk)

        response = self.client.patch(
            url_detalle,
            {"tarifa_diaria": "18000"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["tarifa_diaria"], "18000")

        response = self.client.delete(url_detalle)
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        equipo = EquipoInformatico.objects.get(pk=equipo_id)
        self.assertFalse(equipo.activo)

    def test_api_respeta_permisos_limitados_del_grupo_de_consulta(self):
        permisos = Permission.objects.filter(
            content_type__app_label="inventario",
            codename__in=(
                "view_categoriaequipo",
                "view_equipoinformatico",
            ),
        )
        grupo = Group.objects.create(name="API Solo Lectura")
        grupo.permissions.set(permisos)
        cliente = User.objects.create_user(
            username="api-cliente",
            password="SecureClientPass123!",
        )
        cliente.groups.add(grupo)
        token_response = self.client.post(
            reverse("token_obtain_pair"),
            {
                "username": "api-cliente",
                "password": "SecureClientPass123!",
            },
            format="json",
        )
        self.assertEqual(token_response.status_code, status.HTTP_200_OK)
        self.client.force_authenticate(user=None)
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {token_response.data['access']}"
        )

        response = self.client.get(reverse("api-equipo-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        response = self.client.post(reverse("api-categoria-list"), {
            "nombre": "No autorizada",
            "descripcion": "",
            "activo": True,
        }, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_jwt_deniega_solicitudes_sin_token_y_permite_renovar_token(self):
        cliente_api = APIClient()
        response = cliente_api.get(reverse("api-equipo-list"))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

        cliente = User.objects.create_user(
            username="token-client",
            password="SecureClientPass123!",
        )
        response = cliente_api.post(
            reverse("token_obtain_pair"),
            {
                "username": cliente.username,
                "password": "SecureClientPass123!",
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("refresh", response.data)
        self.assertIn("access", response.data)

        response = cliente_api.post(
            reverse("token_refresh"),
            {"refresh": response.data["refresh"]},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)

    def test_api_no_elimina_categoria_protegida(self):
        EquipoInformatico.objects.create(
            codigo_sku="API-LINKED",
            nombre="Equipo asociado",
            categoria=self.categoria,
            especificaciones="Protección de categoría",
            tarifa_diaria=1000,
            precio_venta=100000,
            monto_garantia=5000,
            stock=1,
        )

        response = self.client.delete(
            reverse("api-categoria-detail", args=[self.categoria.pk])
        )

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertTrue(CategoriaEquipo.objects.filter(pk=self.categoria.pk).exists())

    def test_pagina_demo_frontend_renderiza_formulario_de_consumo(self):
        response = self.client.get(reverse("inventario:api_demo"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertContains(response, "Consumo de API REST")
        self.assertContains(response, "Obtener equipos desde la API")
        self.assertContains(response, "js/api_demo.js")
