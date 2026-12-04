# TechRental & Build - Sistema de Cotización y Arriendo de Flotas TI

Plataforma web desarrollada en Django y Bootstrap 5 para la gestión de arriendo de equipamiento informático empresarial y armado de computadores a medida.

## 📋 Ficha de Registro del Proyecto

* **Nombre de la Organización:** TechRental & Build Chile
* **Modelo de Negocio / Giro:** Arriendo de equipamiento informático para empresas y usuarios 
* **Integrantes del Equipo:** Benjamin Canales 21.788.262-1
* **Entidad de Contexto / Agrupación (ORM):** `CategoriaEquipo`
* **Entidad Principal Gestionable (ORM):** `EquipoInformatico`
* **Propósito de la Sesión (`request.session`):** Cotizador de flota con cálculo transitorio de días de arriendo, IVA (19%) y garantía reembolsable.

Edita `.env` y reemplaza `SECRET_KEY` por una clave aleatoria privada. Luego instala las dependencias e inicializa la aplicación:

```powershell
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py poblar_datos
python manage.py runserver
```

## 🔐 Usuarios de prueba

El comando `python manage.py poblar_datos` crea estas cuentas para pruebas locales:

| Tipo de cuenta | Usuario | Contraseña |
|---|---|---|
| Administrador | `admin_test` | `admin123` |
| Cliente | `cliente_test` | `cliente123` |

`cliente_test` pertenece al grupo `Consulta API Inventario`, que tiene únicamente permisos de lectura para categorías y equipos. No puede crear, modificar ni eliminar esos modelos.

## API REST de inventario

La API JSON está disponible bajo `/api/`:

| Recurso | Colección | Detalle |
|---|---|---|
| Categorías | `/api/categorias/` | `/api/categorias/<id>/` |
| Equipos | `/api/equipos/` | `/api/equipos/<id>/` |

Las colecciones aceptan `GET` y `POST`; los detalles aceptan `GET`, `PUT`, `PATCH` y `DELETE`. Las solicitudes requieren los permisos del modelo. `cliente_test` puede consultar; el superusuario puede realizar operaciones CRUD. El `DELETE` de equipos realiza una baja lógica; una categoría asociada a equipos responde `409 Conflict`.

Para obtener un par de tokens, envía `POST /api/token/` con `username` y `password`. Envía el token de acceso como `Authorization: Bearer <access>` para consumir la API. Renueva el token con `POST /api/token/refresh/` enviando `refresh`.

La página **Demo API** (en `/inventario/api-demo/`) realiza este flujo desde el navegador: solicita un JWT y consume `GET /api/equipos/`. Usa `cliente_test` para comprobar la consulta de solo lectura y `admin_test` para probar acceso administrativo.

---

## Bitácora de Prompts e Inteligencia Artificial

### Casos de Uso Documentados:

1. **Caso 1: Arquitectura ORM y Integridad Referencial**
   * **Prompt:** *"¿Cómo definir la relación entre CategoriaEquipo y EquipoInformatico en Django para evitar el borrado en cascada y aplicar validaciones de valores numéricos no negativos?"*
   * **Respuesta Técnica:** Se recomendó el uso de `on_delete=models.PROTECT` para proteger la integridad referencial y `MinValueValidator(0)` en `tarifa_diaria` y `monto_garantia`.
   * **Adaptación Aplicada:** Se integró en `apps/inventario/models.py`.

2. **Caso 2: Manipulación de Sesión HTTP (`request.session`)**
   * **Prompt:** *"Necesito implementar una canasta en request.session en Django que acumule equipos, permita modificar la cantidad de días de uso por ítem y calcule subtotal, IVA del 19% y garantía."*
   * **Respuesta Técnica:** Uso de diccionarios dentro de `request.session`, bandera `request.session.modified = True` y Context Processor global para el contador del Navbar.
   * **Adaptación Aplicada:** Se programaron las funciones en `apps/cotizaciones/views.py` y `context_processors.py`.

3. **Caso 3: Seguridad de Vistas y Roles (Decoradores)**
   * **Prompt:** *"¿Cómo restringir el acceso a las vistas de creación, edición y eliminación de equipos solo a usuarios administradores o personal de tienda en Django?"*
   * **Respuesta Técnica:** Uso combinado de los decoradores `@login_required` y `@user_passes_test(es_administrador)`.
   * **Adaptación Aplicada:** Aplicado a todas las rutas de Backoffice en `apps/inventario/views.py`.

---
