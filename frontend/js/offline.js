/**
 * Gestión de datos offline usando IndexedDB.
 * Permite trabajar sin conexión y sincronizar después.
 */

const DB_NAME = 'ControlProyectosDB';
const DB_VERSION = 1;
const STORE_ITEMS = 'items';
const STORE_STATS = 'stats';

class OfflineManager {
    constructor() {
        this.db = null;
        this.isOnline = navigator.onLine;
        this.setupEventListeners();
    }

    /**
     * Configura listeners para cambios de conexión.
     */
    setupEventListeners() {
        window.addEventListener('online', () => {
            this.isOnline = true;
            console.log('Conexión restaurada');
            this.syncData();
        });

        window.addEventListener('offline', () => {
            this.isOnline = false;
            console.log('Sin conexión - Modo offline activado');
        });
    }

    /**
     * Inicializa la base de datos IndexedDB.
     */
    async initDB() {
        return new Promise((resolve, reject) => {
            const request = indexedDB.open(DB_NAME, DB_VERSION);

            request.onerror = () => {
                console.error('Error al abrir IndexedDB:', request.error);
                reject(request.error);
            };

            request.onsuccess = () => {
                this.db = request.result;
                console.log('IndexedDB inicializada');
                resolve(this.db);
            };

            request.onupgradeneeded = (event) => {
                const db = event.target.result;

                // Store para ítems
                if (!db.objectStoreNames.contains(STORE_ITEMS)) {
                    const itemsStore = db.createObjectStore(STORE_ITEMS, { keyPath: 'id' });
                    itemsStore.createIndex('estado', 'estado_actual', { unique: false });
                    itemsStore.createIndex('gestor', 'gestor', { unique: false });
                }

                // Store para estadísticas
                if (!db.objectStoreNames.contains(STORE_STATS)) {
                    db.createObjectStore(STORE_STATS, { keyPath: 'id' });
                }
            };
        });
    }

    /**
     * Guarda ítems en IndexedDB.
     */
    async saveItems(items) {
        if (!this.db) {
            await this.initDB();
        }

        return new Promise((resolve, reject) => {
            const transaction = this.db.transaction([STORE_ITEMS], 'readwrite');
            const store = transaction.objectStore(STORE_ITEMS);

            // Limpiar store existente
            store.clear();

            // Guardar cada ítem
            items.forEach(item => {
                store.put(item);
            });

            transaction.oncomplete = () => {
                console.log(`${items.length} ítems guardados en IndexedDB`);
                resolve();
            };

            transaction.onerror = () => {
                console.error('Error al guardar en IndexedDB:', transaction.error);
                reject(transaction.error);
            };
        });
    }

    /**
     * Obtiene ítems de IndexedDB.
     */
    async getItems(filters = {}) {
        if (!this.db) {
            await this.initDB();
        }

        return new Promise((resolve, reject) => {
            const transaction = this.db.transaction([STORE_ITEMS], 'readonly');
            const store = transaction.objectStore(STORE_ITEMS);
            const request = store.getAll();

            request.onsuccess = () => {
                let items = request.result;

                // Aplicar filtros
                if (filters.estado) {
                    items = items.filter(item => item.estado_actual === filters.estado);
                }
                if (filters.gestor) {
                    const gestorLower = filters.gestor.toLowerCase();
                    items = items.filter(item => 
                        item.gestor && item.gestor.toLowerCase().includes(gestorLower)
                    );
                }
                if (filters.proveedor) {
                    const proveedorLower = filters.proveedor.toLowerCase();
                    items = items.filter(item => 
                        item.proveedor && item.proveedor.toLowerCase().includes(proveedorLower)
                    );
                }

                resolve(items);
            };

            request.onerror = () => {
                reject(request.error);
            };
        });
    }

    /**
     * Guarda estadísticas en IndexedDB.
     */
    async saveStats(stats) {
        if (!this.db) {
            await this.initDB();
        }

        return new Promise((resolve, reject) => {
            const transaction = this.db.transaction([STORE_STATS], 'readwrite');
            const store = transaction.objectStore(STORE_STATS);
            
            store.put({ id: 'current', ...stats, timestamp: Date.now() });

            transaction.oncomplete = () => resolve();
            transaction.onerror = () => reject(transaction.error);
        });
    }

    /**
     * Obtiene estadísticas de IndexedDB.
     */
    async getStats() {
        if (!this.db) {
            await this.initDB();
        }

        return new Promise((resolve, reject) => {
            const transaction = this.db.transaction([STORE_STATS], 'readonly');
            const store = transaction.objectStore(STORE_STATS);
            const request = store.get('current');

            request.onsuccess = () => {
                resolve(request.result || null);
            };

            request.onerror = () => {
                reject(request.error);
            };
        });
    }

    /**
     * Sincroniza datos con el servidor cuando hay conexión.
     */
    async syncData() {
        if (!this.isOnline) {
            console.log('Sin conexión - No se puede sincronizar');
            return;
        }

        try {
            // Cargar datos del servidor
            const items = await apiClient.getItems();
            const stats = await apiClient.getDashboardStats();

            // Guardar en IndexedDB
            await this.saveItems(items);
            await this.saveStats(stats);

            console.log('Datos sincronizados correctamente');
            return { items, stats };
        } catch (error) {
            console.error('Error al sincronizar:', error);
            throw error;
        }
    }

    /**
     * Verifica si hay conexión.
     */
    isConnected() {
        return this.isOnline;
    }
}

// Instancia global del gestor offline
const offlineManager = new OfflineManager();

