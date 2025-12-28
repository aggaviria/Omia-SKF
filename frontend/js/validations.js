/**
 * Validaciones del frontend.
 * Aplica las mismas reglas del backend antes de enviar datos.
 */

class Validator {
    /**
     * Valida si se puede actualizar un ítem con los nuevos valores.
     */
    static validateUpdate(item, updates) {
        const errors = [];

        // Validar transiciones de estado
        if (updates.estado_actual) {
            const error = this.validateStateTransition(item, updates.estado_actual);
            if (error) errors.push(error);
        }

        // Validar bloqueos
        const bloqueos = this.checkBlockers(item, updates);
        if (bloqueos.length > 0) {
            errors.push(...bloqueos);
        }

        // Validar campos requeridos según estado
        const requiredErrors = this.validateRequiredFields(updates);
        if (requiredErrors.length > 0) {
            errors.push(...requiredErrors);
        }

        return {
            valid: errors.length === 0,
            errors: errors
        };
    }

    /**
     * Valida transición de estado.
     */
    static validateStateTransition(item, newState) {
        const currentState = item.estado_actual;
        
        // Estados válidos
        const validStates = [
            'REGISTRADO', 'PXQ_PENDIENTE', 'PXQ_RECIBIDO',
            'SOLPED_PENDIENTE', 'SOLPED_AUTORIZADA', 'ODS_VIGENTE',
            'EN_EJECUCION', 'SERVICIO_EJECUTADO',
            'FACTURACION_PENDIENTE', 'FACTURADO'
        ];

        if (!validStates.includes(newState)) {
            return `Estado inválido: ${newState}`;
        }

        // Reglas de transición
        const transitions = {
            'REGISTRADO': ['PXQ_PENDIENTE'],
            'PXQ_PENDIENTE': ['PXQ_RECIBIDO'],
            'PXQ_RECIBIDO': ['SOLPED_PENDIENTE'],
            'SOLPED_PENDIENTE': ['SOLPED_AUTORIZADA'],
            'SOLPED_AUTORIZADA': ['ODS_VIGENTE'],
            'ODS_VIGENTE': ['EN_EJECUCION'],
            'EN_EJECUCION': ['SERVICIO_EJECUTADO'],
            'SERVICIO_EJECUTADO': ['FACTURACION_PENDIENTE'],
            'FACTURACION_PENDIENTE': ['FACTURADO']
        };

        const allowedStates = transitions[currentState] || [];
        if (currentState && !allowedStates.includes(newState) && newState !== currentState) {
            return `No se puede cambiar de ${currentState} a ${newState}`;
        }

        return null;
    }

    /**
     * Verifica bloqueos activos.
     */
    static checkBlockers(item, updates) {
        const blockers = [];
        const merged = { ...item, ...updates };

        // Bloqueo: Diferencia de valor
        if (merged.diferencia_valor !== null && merged.diferencia_valor !== 0) {
            blockers.push(`Bloqueo: Diferencia de valor = ${merged.diferencia_valor}`);
        }

        // Bloqueo: Paso 3 sin PxQ
        if (merged.solped_fecha && (!merged.pxq || !merged.recibido_fecha)) {
            blockers.push('No se puede avanzar al Paso 3 sin PxQ recibido');
        }

        // Bloqueo: Paso 4 sin SOLPED autorizada
        if ((merged.ods || merged.ods_numero) && 
            (merged.status !== 'A' || !merged.autorizada_fecha)) {
            blockers.push('No se puede avanzar al Paso 4 sin SOLPED autorizada');
        }

        // Bloqueo: Facturación sin requisitos
        if (merged.facturacion_fecha) {
            if (!merged.avance_porcentaje || merged.avance_porcentaje < 100) {
                blockers.push('No se puede facturar si % Avance < 100%');
            }
            if (merged.vobo !== true) {
                blockers.push('No se puede facturar sin VoBo aprobado');
            }
        }

        return blockers;
    }

    /**
     * Valida campos requeridos según el estado.
     */
    static validateRequiredFields(updates) {
        const errors = [];

        // Validaciones básicas
        if (updates.avance_porcentaje !== undefined) {
            if (updates.avance_porcentaje < 0 || updates.avance_porcentaje > 100) {
                errors.push('El avance debe estar entre 0 y 100%');
            }
        }

        if (updates.costo_total !== undefined && updates.costo_total < 0) {
            errors.push('El costo total no puede ser negativo');
        }

        return errors;
    }

    /**
     * Formatea un error para mostrar al usuario.
     */
    static formatError(error) {
        if (typeof error === 'string') {
            return error;
        }
        return error.message || 'Error de validación';
    }
}

