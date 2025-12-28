/**
 * Lógica principal del dashboard.
 * Coordina la carga de datos, visualización y eventos.
 */

class Dashboard {
    constructor() {
        this.items = [];
        this.stats = null;
        this.filters = {};
        this.currentItem = null;
    }

    /**
     * Inicializa el dashboard.
     */
    async init() {
        console.log('Inicializando dashboard...');

        // Inicializar IndexedDB
        try {
            await offlineManager.initDB();
        } catch (error) {
            console.error('Error al inicializar IndexedDB:', error);
        }

        // Configurar event listeners
        this.setupEventListeners();

        // Cargar datos
        await this.loadData();

        // Renderizar
        this.renderStats();
        this.renderTable();
    }

    /**
     * Configura los event listeners.
     */
    setupEventListeners() {
        // Filtros
        document.getElementById('btn-filter').addEventListener('click', () => {
            this.applyFilters();
        });

        // Enter en campos de filtro
        ['filter-estado', 'filter-gestor', 'filter-proveedor', 'filter-item'].forEach(id => {
            const element = document.getElementById(id);
            if (element) {
                element.addEventListener('keypress', (e) => {
                    if (e.key === 'Enter') {
                        this.applyFilters();
                    }
                });
            }
        });

        // Botón sincronizar
        document.getElementById('btn-sync').addEventListener('click', () => {
            this.syncData();
        });

        // Botón cargar Excel
        document.getElementById('btn-upload-excel').addEventListener('click', () => {
            this.showUploadDialog();
        });

        // Botón nuevo
        const btnNew = document.getElementById('btn-new');
        if (btnNew) {
            btnNew.addEventListener('click', () => this.showCreateForm());
        }
    }

    /**
     * Carga datos desde API o IndexedDB.
     */
    async loadData() {
        try {
            // Intentar cargar desde API
            if (offlineManager.isConnected()) {
                try {
                    this.items = await apiClient.getItems(this.filters);
                    this.stats = await apiClient.getDashboardStats();

                    // Guardar en IndexedDB
                    await offlineManager.saveItems(this.items);
                    await offlineManager.saveStats(this.stats);
                } catch (error) {
                    console.warn('Error al cargar desde API, usando datos offline:', error);
                    // Cargar desde IndexedDB
                    this.items = await offlineManager.getItems(this.filters);
                    const cachedStats = await offlineManager.getStats();
                    this.stats = cachedStats || { total_items: 0, vencidos: 0, en_riesgo: 0, en_tiempo: 0, facturados: 0 };
                }
            } else {
                // Modo offline - cargar desde IndexedDB
                console.log('Modo offline - cargando desde IndexedDB');
                this.items = await offlineManager.getItems(this.filters);
                const cachedStats = await offlineManager.getStats();
                this.stats = cachedStats || { total_items: 0, vencidos: 0, en_riesgo: 0, en_tiempo: 0, facturados: 0 };
            }
        } catch (error) {
            console.error('Error al cargar datos:', error);
            this.showError('Error al cargar datos. Verifique la conexión.');
        }
    }

    /**
     * Sincroniza datos con el servidor.
     */
    async syncData() {
        const btn = document.getElementById('btn-sync');
        btn.disabled = true;
        btn.innerHTML = '<span class="spinner-border spinner-border-sm"></span>';

        try {
            const data = await offlineManager.syncData();
            if (data) {
                this.items = data.items;
                this.stats = data.stats;
                this.renderStats();
                this.renderTable();
                this.showSuccess('Datos sincronizados correctamente');
            }
        } catch (error) {
            this.showError('Error al sincronizar: ' + error.message);
        } finally {
            btn.disabled = false;
            btn.innerHTML = '<svg xmlns="http://www.w3.org/2000/svg" class="icon icon-tabler icon-tabler-refresh" width="24" height="24" viewBox="0 0 24 24" stroke-width="2" stroke="currentColor" fill="none" stroke-linecap="round" stroke-linejoin="round"><path stroke="none" d="M0 0h24v24H0z" fill="none"/><path d="M20 11a8.1 8.1 0 0 0 -15.5 -2m-.5 -4v4h4"/><path d="M4 13a8.1 8.1 0 0 0 15.5 2m.5 4v-4h-4"/></svg>';
        }
    }

    /**
     * Aplica filtros.
     */
    applyFilters() {
        this.filters = {
            estado: document.getElementById('filter-estado').value,
            gestor: document.getElementById('filter-gestor').value,
            proveedor: document.getElementById('filter-proveedor').value,
            item: document.getElementById('filter-item').value
        };

        this.loadData().then(() => {
            this.renderTable();
        });
    }

    /**
     * Renderiza las estadísticas.
     */
    renderStats() {
        if (!this.stats) return;

        document.getElementById('stat-total').textContent = this.stats.total_items || 0;
        document.getElementById('stat-vencidos').textContent = this.stats.vencidos || 0;
        document.getElementById('stat-riesgo').textContent = this.stats.en_riesgo || 0;
        document.getElementById('stat-facturados').textContent = this.stats.facturados || 0;

        // Badges en navbar
        document.getElementById('badge-vencidos').textContent = this.stats.vencidos || 0;
        document.getElementById('badge-riesgo').textContent = this.stats.en_riesgo || 0;
        document.getElementById('badge-ok').textContent = this.stats.en_tiempo || 0;
    }

    /**
     * Renderiza la tabla de proyectos.
     */
    renderTable() {
        const tbody = document.getElementById('table-body');
        
        if (this.items.length === 0) {
            tbody.innerHTML = '<tr><td colspan="7" class="text-center">No hay proyectos para mostrar</td></tr>';
            return;
        }

        tbody.innerHTML = this.items.map(item => {
            const estado = item.estado_actual || 'SIN_ESTADO';
            const avance = item.avance_porcentaje || 0;
            const alertas = item.alertas || [];
            const alertasCriticas = alertas.filter(a => {
                const nivel = a.nivel;
                return nivel === 'CRITICA' || nivel === 'NivelAlerta.CRITICA' || (typeof nivel === 'object' && nivel.value === 'CRITICA');
            }).length;
            const alertasAltas = alertas.filter(a => {
                const nivel = a.nivel;
                return nivel === 'ALTA' || nivel === 'NivelAlerta.ALTA' || (typeof nivel === 'object' && nivel.value === 'ALTA');
            }).length;

            // Determinar color de estado
            let estadoClass = 'bg-secondary';
            if (alertasCriticas > 0) estadoClass = 'bg-red';
            else if (alertasAltas > 0) estadoClass = 'bg-yellow';
            else if (estado.includes('FACTURADO')) estadoClass = 'bg-green';

            return `
                <tr onclick="dashboard.showItemDetail(${item.id})" style="cursor: pointer;">
                    <td><strong>${item.item || 'N/A'}</strong></td>
                    <td><span class="badge ${estadoClass}">${estado.substring(0, 30)}</span></td>
                    <td>${item.gestor || 'N/A'}</td>
                    <td>${item.proveedor || 'N/A'}</td>
                    <td>
                        <div class="progress progress-sm">
                            <div class="progress-bar" style="width: ${avance}%">${avance}%</div>
                        </div>
                    </td>
                    <td>
                        ${alertasCriticas > 0 ? `<span class="badge bg-red">${alertasCriticas} críticas</span>` : ''}
                        ${alertasAltas > 0 ? `<span class="badge bg-yellow">${alertasAltas} altas</span>` : ''}
                        ${alertasCriticas === 0 && alertasAltas === 0 ? '<span class="badge bg-green">OK</span>' : ''}
                    </td>
                    <td>
                        <button class="btn btn-sm btn-primary" onclick="event.stopPropagation(); dashboard.showItemDetail(${item.id})">
                            Ver
                        </button>
                    </td>
                </tr>
            `;
        }).join('');
    }

    /**
     * Muestra el detalle de un ítem.
     */
    async showItemDetail(itemId) {
        try {
            let item;
            
            if (offlineManager.isConnected()) {
                item = await apiClient.getItem(itemId);
            } else {
                item = this.items.find(i => i.id === itemId);
            }

            if (!item) {
                this.showError('Ítem no encontrado');
                return;
            }

            this.currentItem = item;
            this.renderItemDetail(item);

            // Mostrar modal
            const modal = new bootstrap.Modal(document.getElementById('modal-detalle'));
            modal.show();
        } catch (error) {
            console.error('Error al cargar detalle:', error);
            this.showError('Error al cargar el detalle del proyecto');
        }
    }

    /**
     * Renderiza el detalle del ítem en el modal.
     */
    renderItemDetail(item) {
        const analisis = item.analisis || {};
        const alertas = item.alertas || [];

        const excluded = new Set(['id','analisis','alertas']);
        const intFields = new Set(['duracion_dias','dias_transcurridos']);
        const floatFields = new Set(['costo_total','avance_porcentaje','valor_facturado','diferencia_valor','provision']);
        const boolFields = new Set(['poliza_entregada','vobo']);
        const dateFields = new Set([
            'registro_fecha','solicitud_fecha','enviado_fecha','recibido_fecha','solped_fecha','autorizada_fecha','ods_vigencia','inicio_fecha','fin_fecha','facturacion_fecha'
        ]);
        const longTextFields = new Set(['descripcion_alcance','observaciones']);

        const sections = {
            'Identificación': ['item','registro_fecha','descripcion_alcance','gestor','planeador','estado_actual'],
            'Gestión con Ecopetrol': ['solicitud_fecha','pxq','enviado_fecha','recibido_fecha'],
            'SAP / SOLPED': ['solped_fecha','solped_numero','asignado','status','autorizada_fecha'],
            'ODS / Documentación': ['ods','ods_vigencia','poliza','poliza_entregada'],
            'Ejecución del Servicio': ['proveedor','costo_total','inicio_fecha','fin_fecha','avance_porcentaje','duracion_dias','dias_transcurridos'],
            'Facturación': ['vobo','facturacion_fecha','valor_facturado','em','periodo','cvc','diferencia_valor','provision'],
            'Adicionales': ['ot','especialidad','tipo_servicio','observaciones']
        };
        // Incluir campos no listados explícitamente en Adicionales
        const listed = new Set(Object.values(sections).flat());
        Object.keys(item).forEach(k => {
            if (!excluded.has(k) && !listed.has(k)) sections['Adicionales'].push(k);
        });

        const getFieldType = (key) => {
            if (boolFields.has(key)) return 'bool';
            if (dateFields.has(key) || key.endsWith('_fecha')) return 'date';
            if (intFields.has(key)) return 'int';
            if (floatFields.has(key)) return 'float';
            if (longTextFields.has(key)) return 'textarea';
            return 'text';
        };

        const formatDate = (val) => {
            if (!val) return '';
            // Si viene en ISO con hora, tomar solo fecha
            try {
                const s = String(val);
                if (s.length >= 10) return s.substring(0,10);
                return s;
            } catch { return ''; }
        };

        const renderInput = (key, value) => {
            const type = getFieldType(key);
            const v = value == null ? '' : value;
            if (type === 'date') {
                return `<input class="form-control" data-field="${key}" data-type="date" type="date" value="${formatDate(v)}" />`;
            }
            if (type === 'bool') {
                const val = (v === true || String(v).toUpperCase() === 'SI');
                return `
                    <select class="form-select" data-field="${key}" data-type="bool">
                        <option value="true" ${val ? 'selected' : ''}>SI</option>
                        <option value="false" ${!val ? 'selected' : ''}>NO</option>
                    </select>`;
            }
            if (type === 'int') {
                return `<input class="form-control" data-field="${key}" data-type="int" type="number" step="1" value="${v}" />`;
            }
            if (type === 'float') {
                const step = key === 'avance_porcentaje' ? '1' : '0.01';
                const min = key === 'avance_porcentaje' ? '0' : '';
                const max = key === 'avance_porcentaje' ? '100' : '';
                return `<input class="form-control" data-field="${key}" data-type="float" type="number" step="${step}" ${min?`min="${min}"`:''} ${max?`max="${max}"`:''} value="${v}" />`;
            }
            if (type === 'textarea') {
                const safe = String(v).replace(/</g,'&lt;').replace(/>/g,'&gt;');
                return `<textarea class="form-control" rows="2" data-field="${key}" data-type="text">${safe}</textarea>`;
            }
            // text por defecto
            const safe = String(v).replace(/"/g,'&quot;');
            return `<input class="form-control" data-field="${key}" data-type="text" type="text" value="${safe}" />`;
        };

        const renderSection = (title, fields) => {
            const rows = fields.map(f => `
                <tr>
                    <th style="width:35%">${f.replaceAll('_',' ').toUpperCase()}</th>
                    <td>${renderInput(f, item[f])}</td>
                </tr>
            `).join('');
            return `
                <h4>${title}</h4>
                <table class="table table-sm">${rows}</table>
            `;
        };

        const leftContent = Object.entries(sections).map(([title, fields]) => renderSection(title, fields)).join('');

        const analysisHtml = `
            <h4>Análisis</h4>
            <p><strong>Paso Actual:</strong> ${analisis.paso_actual || 'N/A'}</p>
            <p><strong>Próxima Acción:</strong> ${analisis.proxima_accion?.accion || 'N/A'}</p>
            <p><strong>Responsable:</strong> ${analisis.proxima_accion?.responsable || 'N/A'}</p>
            ${analisis.bloqueos_activos && analisis.bloqueos_activos[0] !== 'Ninguno' ? `
                <div class="mt-3">
                    <h4 class="text-danger">Bloqueos Activos</h4>
                    <ul>
                        ${analisis.bloqueos_activos.map(b => `<li>${b}</li>`).join('')}
                    </ul>
                </div>
            ` : ''}
        `;

        const alertsHtml = `
            <h4>Alertas</h4>
            <div class="list-group">
                ${alertas.map(alerta => {
                    const nivel = typeof alerta.nivel === 'object' ? alerta.nivel.value : alerta.nivel;
                    return `
                    <div class="list-group-item">
                        <div class="d-flex align-items-center">
                            <span class="badge bg-${this.getAlertColor(nivel)} me-2">${nivel}</span>
                            <div>
                                <strong>${alerta.titulo}</strong>
                                <p class="mb-0">${alerta.mensaje}</p>
                                <small class="text-muted">${alerta.accion}</small>
                            </div>
                        </div>
                    </div>`;
                }).join('')}
            </div>
        `;

        // Helpers para layout tipo ficha
        const labelMap = {
            // Descripción General
            item: 'Ítem',
            estado_actual: 'Estado',
            ot_sp: 'OT/SP',
            aviso: 'Aviso',
            descripcion_alcance: 'Descripción del Alcance',
            tag: 'TAG',
            ubicacion: 'Ubicación',
            periodicidad: 'Periodicidad',
            especialidad: 'Especialidad',
            clase: 'Clase',
            tipo: 'Tipo',
            tipo_servicio: 'Tipo',
            gestor: 'Gestor Ecopetrol',
            planeador: 'Planeador OMIA I SKF',
            registro_fecha: 'Registro',
            // Gestión PxQ
            solicitud_fecha: 'Solicitud',
            desarrollo: 'Desarrollo',
            pxq: 'PxQ',
            enviado_fecha: 'Envío',
            recibido_fecha: 'Aprobación de Oferta',
            // SAP / SOLPED
            solped_fecha: 'Fecha SOLPED',
            solped_numero: 'SOLPED',
            asignado: 'Solicitado por',
            status: 'Status',
            autorizada_fecha: 'Autorización',
            // ODS / Documentación
            ods: 'ODS',
            ods_vigencia: 'Vigencia ODS',
            poliza: 'Póliza',
            poliza_entregada: 'Póliza Entregada',
            // Servicio
            proveedor: 'Proveedor',
            moneda: 'Moneda',
            costo_total: 'Costo Total',
            inicio_fecha: 'Inicio',
            fin_fecha: 'Fin',
            calificacion: 'Calificación',
            avance_porcentaje: '% Avance',
            duracion_dias: 'Duración',
            dias_transcurridos: 'Días Acumulados',
            // Facturación
            vobo: 'VoBo',
            facturacion_fecha: 'Fecha Facturación',
            valor_facturado: 'Valor',
            em: '# EM',
            periodo: 'Periodo',
            cvc: 'CVC',
            diferencia_valor: 'Diferencia',
            provision: 'Provisión',
            // Otros
            observaciones: 'Observaciones'
        };
        const hasKey = (k) => Object.prototype.hasOwnProperty.call(item, k);
        const fg = (key, col = 'col-md-4') => {
            if (!hasKey(key)) return '';
            return `
            <div class="${col} mb-2">
                <label class="form-label"><strong>${labelMap[key] || key}</strong></label>
                ${renderInput(key, item[key])}
            </div>`;
        };
        const fgr = (key, col = 'col-md-4') => {
            // Force render: shows the field even if key not present in item
            const label = labelMap[key] || key;
            return `
            <div class="${col} mb-2">
                <label class="form-label"><strong>${label}</strong></label>
                ${renderInput(key, item[key])}
            </div>`;
        };
        const pickKey = (keys) => keys.find(k => hasKey(k));
        const fga = (keys, labelKey, col = 'col-md-4') => {
            const k = pickKey(keys);
            if (!k) return '';
            const label = labelMap[labelKey || k] || (labelKey || k);
            return `
            <div class="${col} mb-2">
                <label class="form-label"><strong>${label}</strong></label>
                ${renderInput(k, item[k])}
            </div>`;
        };
        const fgaStrict = (keys, labelKey, col = 'col-md-4') => {
            // Always render using first available key or fallback to first candidate
            const k = pickKey(keys) || keys[0];
            const label = labelMap[labelKey || k] || (labelKey || k);
            return `
            <div class="${col} mb-2">
                <label class="form-label"><strong>${label}</strong></label>
                ${renderInput(k, item[k])}
            </div>`;
        };

        const sectionsHtml = `
            <div class="mb-2">
                <a class="fw-bold text-primary">Descripción General</a>
                <hr/>
                <div class="row">
                    ${fgr('item','col-md-3')}
                    ${fgr('estado_actual','col-md-3')}
                    ${fgaStrict(['ot_sp','ot'], 'OT/SP','col-md-3')}
                    ${fgr('aviso','col-md-3')}
                </div>
                <div class="row">
                    ${fgr('descripcion_alcance','col-12')}
                </div>
                <div class="row">
                    ${fgr('tag','col-md-4')}
                    ${fgr('ubicacion','col-md-4')}
                    ${fgr('periodicidad','col-md-4')}
                </div>
                <div class="row">
                    ${fgr('especialidad','col-md-4')}
                    ${fgr('clase','col-md-4')}
                    ${fgaStrict(['tipo','tipo_servicio'], 'Tipo','col-md-4')}
                </div>
                <div class="row">
                    ${fgr('gestor','col-md-4')}
                    ${fgr('planeador','col-md-4')}
                    ${fgr('registro_fecha','col-md-4')}
                </div>
            </div>
            <div class="mb-2">
                <a class="fw-bold text-primary">Gestión PxQ</a>
                <hr/>
                <div class="row">
                    ${fg('solicitud_fecha')}
                    ${fg('desarrollo')}
                    ${fg('pxq')}
                </div>
                <div class="row">
                    ${fg('enviado_fecha')}
                    ${fg('recibido_fecha')}
                </div>
            </div>
            <div class="mb-2">
                <a class="fw-bold text-primary">SOLPED</a>
                <hr/>
                <div class="row">
                    ${fg('solped_fecha')}
                    ${fg('solped_numero')}
                    ${fg('asignado')}
                </div>
                <div class="row">
                    ${fg('status')}
                    ${fg('autorizada_fecha')}
                </div>
            </div>
            <div class="mb-2">
                <a class="fw-bold text-primary">ODS / Documentación</a>
                <hr/>
                <div class="row">
                    ${fg('ods')}
                    ${fg('ods_vigencia')}
                    ${fg('poliza')}
                    ${fg('poliza_entregada')}
                </div>
            </div>
            <div class="mb-2">
                <a class="fw-bold text-primary">Servicio</a>
                <hr/>
                <div class="row">
                    ${fg('proveedor')}
                    ${fg('moneda')}
                    ${fg('costo_total')}
                </div>
                <div class="row">
                    ${fg('inicio_fecha')}
                    ${fg('fin_fecha')}
                    ${fg('calificacion')}
                </div>
                <div class="row">
                    ${fg('avance_porcentaje')}
                    ${fg('duracion_dias')}
                    ${fg('dias_transcurridos')}
                </div>
            </div>
            <div class="mb-2">
                <a class="fw-bold text-primary">Facturación</a>
                <hr/>
                <div class="row">
                    ${fg('vobo')}
                    ${fg('facturacion_fecha')}
                    ${fg('valor_facturado')}
                    ${fg('em')}
                </div>
                <div class="row">
                    ${fg('periodo')}
                    ${fg('cvc')}
                    ${fg('diferencia_valor')}
                    ${fg('provision')}
                </div>
            </div>
            ${hasKey('observaciones') ? `
            <div class="mb-2">
                <a class="fw-bold text-primary">Otros</a>
                <hr/>
                <div class="row">
                    ${fg('observaciones','col-12')}
                </div>
            </div>` : ''}
        `;

        const content = `
            <div class="row">
                <div class="col-12">${sectionsHtml}</div>
                <div class="col-12">${analysisHtml}</div>
                ${alertas.length > 0 ? `<div class="col-12 mt-3">${alertsHtml}</div>` : ''}
            </div>
        `;

        document.getElementById('modal-body-content').innerHTML = content;

        // Mostrar botones de guardar/eliminar
        const btnSave = document.getElementById('btn-save-item');
        const btnDelete = document.getElementById('btn-delete-item');
        if (btnSave) btnSave.style.display = 'inline-block';
        if (btnDelete) btnDelete.style.display = 'inline-block';

        // Guardar con casteo por tipo
        if (btnSave) {
            btnSave.onclick = async () => {
                try {
                    const inputs = document.querySelectorAll('#modal-body-content [data-field]');
                    const updates = {};
                    inputs.forEach(inp => {
                        const key = inp.getAttribute('data-field');
                        const t = inp.getAttribute('data-type');
                        let val = inp.value;
                        if (t === 'date') {
                            val = val ? val : null;
                        } else if (t === 'bool') {
                            val = (String(val) === 'true');
                        } else if (t === 'int') {
                            val = val === '' ? null : parseInt(val, 10);
                        } else if (t === 'float') {
                            val = val === '' ? null : parseFloat(val);
                        } else {
                            val = val === '' ? null : val;
                        }
                        updates[key] = val;
                    });
                    await apiClient.updateItem(item.id, updates);
                    this.showSuccess('Guardado correctamente');
                    await this.loadData();
                    this.renderStats();
                    this.renderTable();
                } catch (e) {
                    this.showError(e.message);
                }
            };
        }
        if (btnDelete) {
            btnDelete.onclick = async () => {
                if (!confirm('¿Eliminar este ítem?')) return;
                try {
                    await apiClient.deleteItem(item.id);
                    this.showSuccess('Ítem eliminado');
                    const modalEl = document.getElementById('modal-detalle');
                    const modal = bootstrap.Modal.getInstance(modalEl);
                    modal.hide();
                    await this.loadData();
                    this.renderStats();
                    this.renderTable();
                } catch (e) {
                    this.showError(e.message);
                }
            };
        }
    }

    /**
     * Obtiene el color de Bootstrap para un nivel de alerta.
     */
    getAlertColor(nivel) {
        const nivelStr = typeof nivel === 'object' ? nivel.value : nivel;
        const colors = {
            'CRITICA': 'danger',
            'ALTA': 'warning',
            'MEDIA': 'info',
            'BAJA': 'secondary',
            'INFO': 'success'
        };
        return colors[nivelStr] || 'secondary';
    }

    /**
     * Muestra diálogo para cargar Excel.
     */
    showUploadDialog() {
        const input = document.createElement('input');
        input.type = 'file';
        input.accept = '.xlsx,.xls';
        input.onchange = async (e) => {
            const file = e.target.files[0];
            if (file) {
                try {
                    await apiClient.uploadExcel(file);
                    this.showSuccess('Excel cargado correctamente');
                    await this.loadData();
                    this.renderStats();
                    this.renderTable();
                } catch (error) {
                    this.showError('Error al cargar Excel: ' + error.message);
                }
            }
        };
        input.click();
    }

    /**
     * Muestra mensaje de éxito.
     */
    showSuccess(message) {
        // Implementar toast o alert
        alert(message);
    }

    /**
     * Muestra mensaje de error.
     */
    showError(message) {
        // Implementar toast o alert
        alert('Error: ' + message);
    }

    /**
     * Muestra formulario de creación.
     */
    showCreateForm() {
        this.currentItem = null;
        const content = `
            <div class="row">
                <div class="col-md-6">
                    <h4>Nuevo Ítem</h4>
                    <table class="table table-sm">
                        <tr><th>Ítem:</th><td><input class="form-control" data-field="item" /></td></tr>
                        <tr><th>Estado:</th><td><input class="form-control" data-field="estado_actual" /></td></tr>
                        <tr><th>Gestor:</th><td><input class="form-control" data-field="gestor" /></td></tr>
                        <tr><th>Proveedor:</th><td><input class="form-control" data-field="proveedor" /></td></tr>
                        <tr><th>Avance:</th><td><input class="form-control" data-field="avance_porcentaje" type="number" min="0" max="100" step="1" /></td></tr>
                        <tr><th>Costo Total:</th><td><input class="form-control" data-field="costo_total" type="number" step="0.01" /></td></tr>
                    </table>
                </div>
                <div class="col-md-6">
                    <p>Complete los campos mínimos para crear el registro. Podrá editar más campos luego.</p>
                </div>
            </div>`;
        document.getElementById('modal-body-content').innerHTML = content;

        const btnDelete = document.getElementById('btn-delete-item');
        const btnSave = document.getElementById('btn-save-item');
        if (btnDelete) btnDelete.style.display = 'none';
        if (btnSave) {
            btnSave.style.display = 'inline-block';
            btnSave.onclick = async () => {
                try {
                    const inputs = document.querySelectorAll('#modal-body-content [data-field]');
                    const payload = {};
                    inputs.forEach(inp => {
                        const key = inp.getAttribute('data-field');
                        let val = inp.value;
                        if (key === 'avance_porcentaje' || key === 'costo_total') {
                            val = val === '' ? null : Number(val);
                        }
                        payload[key] = val;
                    });
                    await apiClient.createItem(payload);
                    this.showSuccess('Creado correctamente');
                    const modalEl = document.getElementById('modal-detalle');
                    const modal = bootstrap.Modal.getInstance(modalEl) || new bootstrap.Modal(modalEl);
                    modal.hide();
                    await this.loadData();
                    this.renderStats();
                    this.renderTable();
                } catch (e) {
                    this.showError(e.message);
                }
            };
        }

        const modal = new bootstrap.Modal(document.getElementById('modal-detalle'));
        modal.show();
    }
}

// Inicializar dashboard cuando el DOM esté listo
let dashboard;
document.addEventListener('DOMContentLoaded', () => {
    dashboard = new Dashboard();
    dashboard.init();
});

