/**
 * Cliente API para comunicación con el backend.
 * Maneja todas las peticiones HTTP y gestión de errores.
 */

const API_BASE_URL = 'http://localhost:8000/api';

class ApiClient {
    constructor() {
        this.baseUrl = API_BASE_URL;
    }

    /**
     * Realiza una petición HTTP genérica.
     */
    async request(endpoint, options = {}) {
        const url = `${this.baseUrl}${endpoint}`;
        const config = {
            headers: {
                'Content-Type': 'application/json',
                ...options.headers
            },
            ...options
        };

        try {
            const response = await fetch(url, config);
            
            if (!response.ok) {
                const error = await response.json().catch(() => ({ detail: response.statusText }));
                throw new Error(error.detail || `Error ${response.status}`);
            }

            return await response.json();
        } catch (error) {
            console.error(`Error en petición ${endpoint}:`, error);
            throw error;
        }
    }

    /**
     * Obtiene todos los ítems con filtros opcionales.
     */
    async getItems(filters = {}) {
        const params = new URLSearchParams();
        
        if (filters.estado) params.append('estado', filters.estado);
        if (filters.gestor) params.append('gestor', filters.gestor);
        if (filters.proveedor) params.append('proveedor', filters.proveedor);
        if (filters.item) params.append('item', filters.item);

        const queryString = params.toString();
        const endpoint = `/items${queryString ? `?${queryString}` : ''}`;
        
        return await this.request(endpoint);
    }

    /**
     * Obtiene un ítem específico por ID.
     */
    async getItem(itemId) {
        return await this.request(`/items/${itemId}`);
    }

    /**
     * Actualiza un ítem.
     */
    async updateItem(itemId, updates) {
        return await this.request(`/items/${itemId}/update`, {
            method: 'POST',
            body: JSON.stringify(updates)
        });
    }

    /**
     * Crea un ítem.
     */
    async createItem(payload) {
        return await this.request(`/items`, {
            method: 'POST',
            body: JSON.stringify(payload)
        });
    }

    /**
     * Elimina un ítem.
     */
    async deleteItem(itemId) {
        return await this.request(`/items/${itemId}`, {
            method: 'DELETE'
        });
    }

    /**
     * Obtiene estadísticas del dashboard.
     */
    async getDashboardStats() {
        return await this.request('/dashboard/stats');
    }

    /**
     * Sube un archivo Excel.
     */
    async uploadExcel(file) {
        const formData = new FormData();
        formData.append('file', file);

        return await this.request('/excel/upload', {
            method: 'POST',
            headers: {}, // No establecer Content-Type, el navegador lo hace
            body: formData
        });
    }

    /**
     * Descarga el archivo Excel actual.
     */
    async downloadExcel() {
        const url = `${this.baseUrl}/excel/download`;
        window.open(url, '_blank');
    }

    /**
     * Verifica si el servidor está disponible.
     */
    async checkConnection() {
        try {
            await this.request('/dashboard/stats');
            return true;
        } catch (error) {
            return false;
        }
    }
}

// Instancia global del cliente API
const apiClient = new ApiClient();

