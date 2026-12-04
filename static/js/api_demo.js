document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('api-demo-form');
    const submitButton = document.getElementById('api-demo-submit');
    const statusBox = document.getElementById('api-demo-status');
    const results = document.getElementById('api-demo-results');

    if (!form || !submitButton || !statusBox || !results) {
        return;
    }

    const readJsonResponse = async (response) => {
        const body = await response.json();
        if (!response.ok) {
            const details = body.detail || Object.values(body).flat().join(' ');
            throw new Error(details || `La solicitud falló (${response.status}).`);
        }
        return body;
    };

    const createEquipmentCard = (equipment) => {
        const column = document.createElement('div');
        column.className = 'col-12 col-md-6';

        const card = document.createElement('article');
        card.className = 'card h-100 border-0 shadow-sm rounded-4 p-3';

        const title = document.createElement('h2');
        title.className = 'h5 fw-bold';
        title.textContent = equipment.nombre;

        const sku = document.createElement('p');
        sku.className = 'text-muted mb-2';
        sku.textContent = `SKU: ${equipment.codigo_sku}`;

        const category = document.createElement('p');
        category.className = 'mb-2';
        category.textContent = `Categoría: ${equipment.categoria}`;

        const price = document.createElement('p');
        price.className = 'text-info fw-bold mb-2';
        price.textContent = `Tarifa diaria: $${Number(equipment.tarifa_diaria).toLocaleString('es-CL')} CLP`;

        const state = document.createElement('p');
        state.className = 'small mb-2';
        state.textContent = `Estado: ${equipment.estado} | ${equipment.activo ? 'Activo' : 'Inactivo'}`;

        const description = document.createElement('p');
        description.className = 'text-muted small mb-0';
        description.textContent = equipment.especificaciones;

        card.append(title, sku, category, price, state, description);
        column.append(card);
        return column;
    };

    form.addEventListener('submit', async (event) => {
        event.preventDefault();
        submitButton.disabled = true;
        statusBox.className = 'alert alert-info mt-4 mb-0';
        statusBox.textContent = 'Autenticando y consultando el inventario...';
        results.replaceChildren();

        try {
            const formData = new FormData(form);
            const tokenResponse = await fetch('/api/token/', {
                method: 'POST',
                headers: {
                    'Accept': 'application/json',
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    username: formData.get('username'),
                    password: formData.get('password'),
                }),
            });
            const tokens = await readJsonResponse(tokenResponse);

            const inventoryResponse = await fetch('/api/equipos/', {
                headers: {
                    'Accept': 'application/json',
                    'Authorization': `Bearer ${tokens.access}`,
                },
            });
            const equipment = await readJsonResponse(inventoryResponse);
            if (!Array.isArray(equipment)) {
                throw new Error('La API devolvió un formato de inventario inesperado.');
            }

            equipment.forEach((item) => results.append(createEquipmentCard(item)));
            statusBox.className = 'alert alert-success mt-4 mb-0';
            statusBox.textContent = `Consulta GET completada: ${equipment.length} equipo(s) recibidos.`;
        } catch (error) {
            statusBox.className = 'alert alert-danger mt-4 mb-0';
            statusBox.textContent = error instanceof Error
                ? error.message
                : 'No fue posible consultar la API.';
        } finally {
            submitButton.disabled = false;
        }
    });
});
