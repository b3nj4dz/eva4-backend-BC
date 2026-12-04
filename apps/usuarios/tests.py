from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from apps.cotizaciones.models import ItemCotizacion, SolicitudCotizacion
from .forms import PerfilUsuarioForm, RegistroForm
from .models import PerfilUsuario


class PerfilUsuarioTests(TestCase):
    def test_historial_muestra_dias_solo_para_arriendos(self):
        usuario = User.objects.create_user(username="cliente")
        solicitud = SolicitudCotizacion.objects.create(
            codigo="COT-TEST",
            usuario=usuario,
            subtotal=100,
            garantia=0,
            iva=19,
            total=119,
        )
        ItemCotizacion.objects.create(
            solicitud=solicitud,
            nombre_equipo="Servidor (Arriendo)",
            codigo_sku="RENT-1",
            dias=3,
            cantidad=1,
            subtotal_item=100,
        )
        ItemCotizacion.objects.create(
            solicitud=solicitud,
            nombre_equipo="Servidor (Venta)",
            codigo_sku="SALE-1",
            dias=1,
            cantidad=1,
            subtotal_item=100,
        )
        self.client.force_login(usuario)

        response = self.client.get(reverse("usuarios:perfil"))

        self.assertContains(response, "SKU: RENT-1 | 1 un. | 3 día(s)")
        self.assertContains(response, "SKU: SALE-1 | 1 un.")
        self.assertNotContains(response, "SKU: SALE-1 | 1 un. | 1 día(s)")

    def test_registro_crea_perfil_con_rut_telefono_y_rol_cliente(self):
        form = RegistroForm(data={
            "username": "nuevo-cliente",
            "first_name": "Nuevo",
            "last_name": "Cliente",
            "email": "nuevo@example.com",
            "rut": "12.345.678-5",
            "telefono": "+56 9 1234 5678",
            "password1": "UnaClaveSegura2026!",
            "password2": "UnaClaveSegura2026!",
        })

        self.assertTrue(form.is_valid(), form.errors)
        usuario = form.save()
        perfil = PerfilUsuario.objects.get(usuario=usuario)

        self.assertEqual(perfil.rut, "123456785")
        self.assertEqual(perfil.telefono, "+56 9 1234 5678")
        self.assertEqual(perfil.rol, PerfilUsuario.Rol.CLIENTE)

    def test_usuario_puede_actualizar_sus_datos_de_perfil(self):
        usuario = User.objects.create_user(username="edicion")
        self.client.force_login(usuario)

        response = self.client.post(
            reverse("usuarios:editar_perfil"),
            {
                "first_name": "Nombre actualizado",
                "last_name": "Apellido actualizado",
                "rut": "12.345.678-5",
                "telefono": "+56 9 8765 4321",
            },
        )

        usuario.perfil.refresh_from_db()
        usuario.refresh_from_db()
        self.assertRedirects(response, reverse("usuarios:perfil"))
        self.assertEqual(usuario.perfil.rut, "123456785")
        self.assertEqual(usuario.perfil.telefono, "+56 9 8765 4321")
        self.assertEqual(usuario.first_name, "Nombre actualizado")
        self.assertEqual(usuario.last_name, "Apellido actualizado")
        self.assertEqual(usuario.perfil.rol, PerfilUsuario.Rol.CLIENTE)

    def test_formulario_de_edicion_no_expone_el_rol_institucional(self):
        usuario = User.objects.create_user(username="sin-rol-editable")
        self.client.force_login(usuario)

        response = self.client.get(reverse("usuarios:editar_perfil"))

        self.assertContains(response, "Nombre")
        self.assertContains(response, "RUT")
        self.assertContains(response, "Teléfono")
        self.assertNotContains(response, "Rol institucional")

    def test_edicion_rechaza_rut_que_ya_usa_otro_perfil(self):
        usuario = User.objects.create_user(username="edicion")
        otro_usuario = User.objects.create_user(username="otro")
        usuario.perfil.rut = "111111111"
        usuario.perfil.save()
        otro_usuario.perfil.rut = "222222222"
        otro_usuario.perfil.save()
        self.client.force_login(usuario)

        response = self.client.post(
            reverse("usuarios:editar_perfil"),
            {
                "first_name": "Nombre",
                "last_name": "Apellido",
                "rut": "222222222",
                "telefono": "+56 9 8765 4321",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Este RUT ya está registrado en la plataforma.")
        usuario.perfil.refresh_from_db()
        self.assertEqual(usuario.perfil.rut, "111111111")
