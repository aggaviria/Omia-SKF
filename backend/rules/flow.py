"""
Reglas del flujo del proceso (6 pasos).
Implementa la lógica del PROMPT MAESTRO.
"""

from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timedelta
from enum import Enum

try:
    from ..excel.schema import ItemProyecto, EstadoProceso
except ImportError:
    from excel.schema import ItemProyecto, EstadoProceso


class TipoAlerta(str, Enum):
    """Tipos de alertas del sistema."""
    VENCIDO = "VENCIDO"
    EN_RIESGO = "EN_RIESGO"
    BLOQUEADO = "BLOQUEADO"
    INCONSISTENCIA = "INCONSISTENCIA"
    OK = "OK"


class AnalizadorFlujo:
    """
    Analiza un ítem y determina su estado, alertas y próximas acciones.
    Implementa las reglas del PROMPT MAESTRO.
    """
    
    # SLAs definidos
    SLA_PASO_2 = 15  # días para recibir PxQ
    SLA_PASO_3 = 6   # días para autorizar SOLPED
    
    def analizar(self, item: ItemProyecto) -> Dict[str, Any]:
        """
        Analiza un ítem completo y retorna diagnóstico completo.
        
        Args:
            item: ItemProyecto a analizar
        
        Returns:
            Diccionario con:
            - estado_real: Estado oficial según reglas
            - paso_actual: Paso actual (1-6)
            - cumplimiento_tiempos: Dict con estado de cada paso
            - bloqueos_activos: Lista de bloqueos
            - proxima_accion: Dict con qué hacer y quién
            - observaciones: Lista de inconsistencias
        """
        # Determinar paso actual
        paso_actual = self._determinar_paso_actual(item)
        
        # Determinar estado real
        estado_real = self._determinar_estado_real(item, paso_actual)
        
        # Evaluar cumplimiento de tiempos
        cumplimiento = self._evaluar_cumplimiento_tiempos(item, paso_actual)
        
        # Detectar bloqueos
        bloqueos = self._detectar_bloqueos(item, paso_actual)
        
        # Determinar próxima acción
        proxima_accion = self._determinar_proxima_accion(item, paso_actual, bloqueos)
        
        # Detectar observaciones/inconsistencias
        observaciones = self._detectar_observaciones(item)
        
        return {
            "estado_real": estado_real,
            "paso_actual": paso_actual,
            "cumplimiento_tiempos": cumplimiento,
            "bloqueos_activos": bloqueos,
            "proxima_accion": proxima_accion,
            "observaciones": observaciones
        }
    
    def _determinar_paso_actual(self, item: ItemProyecto) -> int:
        """
        Determina en qué paso del flujo está el ítem (1-6).
        
        Returns:
            Número del paso actual
        """
        # Paso 6 - Facturación
        if (item.avance_porcentaje == 100 and 
            item.valor_facturado is not None and 
            item.vobo is True):
            return 6
        
        # Paso 5 - Ejecución
        if item.inicio_fecha is not None:
            return 5
        
        # Paso 4 - ODS
        if (item.ods is not None and 
            item.ods_vigencia is not None):
            return 4
        
        # Paso 3 - SOLPED
        if item.solped_fecha is not None:
            return 3
        
        # Paso 2 - PxQ
        if item.solicitud_fecha is not None:
            return 2
        
        # Paso 1 - Registro
        return 1
    
    def _determinar_estado_real(self, item: ItemProyecto, paso: int) -> EstadoProceso:
        """
        Determina el estado real según las reglas del flujo.
        
        Args:
            item: ItemProyecto
            paso: Paso actual (1-6)
        
        Returns:
            EstadoProceso oficial
        """
        # Si ya tiene estado y es válido, usarlo (pero validar)
        if item.estado_actual:
            # Validar que el estado sea coherente con el paso
            if self._validar_estado_coherente(item.estado_actual, paso, item):
                try:
                    return EstadoProceso(item.estado_actual)
                except:
                    pass
        
        # Determinar estado según paso
        if paso == 1:
            if item.item and item.registro_fecha:
                return EstadoProceso.REGISTRADO
            return EstadoProceso.REGISTRADO
        
        elif paso == 2:
            if item.recibido_fecha and item.pxq:
                return EstadoProceso.PXQ_RECIBIDO
            return EstadoProceso.PXQ_PENDIENTE
        
        elif paso == 3:
            if item.status == "A" and item.autorizada_fecha:
                return EstadoProceso.SOLPED_AUTORIZADA
            return EstadoProceso.SOLPED_PENDIENTE
        
        elif paso == 4:
            if (item.ods and item.ods_vigencia):
                return EstadoProceso.ODS_VIGENTE
            return EstadoProceso.ODS_VIGENTE
        
        elif paso == 5:
            if item.avance_porcentaje == 100:
                return EstadoProceso.SERVICIO_EJECUTADO
            return EstadoProceso.EN_EJECUCION
        
        elif paso == 6:
            if (item.avance_porcentaje == 100 and 
                item.valor_facturado and 
                item.vobo is True):
                return EstadoProceso.FACTURADO
            return EstadoProceso.FACTURACION_PENDIENTE
        
        return EstadoProceso.REGISTRADO
    
    def _validar_estado_coherente(self, estado: str, paso: int, item: ItemProyecto) -> bool:
        """Valida si un estado es coherente con el paso actual."""
        # Mapeo de estados a pasos esperados
        estados_paso = {
            1: [EstadoProceso.REGISTRADO],
            2: [EstadoProceso.PXQ_PENDIENTE, EstadoProceso.PXQ_RECIBIDO],
            3: [EstadoProceso.SOLPED_PENDIENTE, EstadoProceso.SOLPED_AUTORIZADA],
            4: [EstadoProceso.ODS_VIGENTE],
            5: [EstadoProceso.EN_EJECUCION, EstadoProceso.SERVICIO_EJECUTADO],
            6: [EstadoProceso.FACTURACION_PENDIENTE, EstadoProceso.FACTURADO],
        }
        
        try:
            estado_enum = EstadoProceso(estado)
            return estado_enum in estados_paso.get(paso, [])
        except:
            return False
    
    def _evaluar_cumplimiento_tiempos(self, item: ItemProyecto, paso: int) -> Dict[str, str]:
        """
        Evalúa el cumplimiento de tiempos para cada paso relevante.
        
        Returns:
            Dict con {paso: "OK" | "VENCIDO" | "EN_RIESGO"}
        """
        cumplimiento = {}
        hoy = datetime.now().date()
        
        # Paso 2 - PxQ (10-15 días)
        if item.solicitud_fecha:
            fecha_solicitud = item.solicitud_fecha.date() if isinstance(item.solicitud_fecha, datetime) else item.solicitud_fecha
            dias_transcurridos = (hoy - fecha_solicitud).days
            
            if item.recibido_fecha:
                cumplimiento["Paso 2"] = "OK"
            elif dias_transcurridos > self.SLA_PASO_2:
                cumplimiento["Paso 2"] = "VENCIDO"
            elif dias_transcurridos > 10:
                cumplimiento["Paso 2"] = "EN_RIESGO"
            else:
                cumplimiento["Paso 2"] = "OK"
        
        # Paso 3 - SOLPED (3-6 días)
        if item.solped_fecha:
            fecha_solped = item.solped_fecha.date() if isinstance(item.solped_fecha, datetime) else item.solped_fecha
            dias_transcurridos = (hoy - fecha_solped).days
            
            if item.autorizada_fecha:
                cumplimiento["Paso 3"] = "OK"
            elif dias_transcurridos > self.SLA_PASO_3:
                cumplimiento["Paso 3"] = "VENCIDO"
            elif dias_transcurridos > 3:
                cumplimiento["Paso 3"] = "EN_RIESGO"
            else:
                cumplimiento["Paso 3"] = "OK"
        
        # Paso 5 - Ejecución (avance vs tiempo)
        if item.inicio_fecha and item.avance_porcentaje is not None:
            if item.avance_porcentaje < 100:
                fecha_inicio = item.inicio_fecha.date() if isinstance(item.inicio_fecha, datetime) else item.inicio_fecha
                dias_transcurridos = (hoy - fecha_inicio).days
                
                if item.duracion_dias and dias_transcurridos > item.duracion_dias:
                    cumplimiento["Paso 5"] = "EN_RIESGO"
                else:
                    cumplimiento["Paso 5"] = "OK"
            else:
                cumplimiento["Paso 5"] = "OK"
        
        return cumplimiento
    
    def _detectar_bloqueos(self, item: ItemProyecto, paso: int) -> List[str]:
        """
        Detecta bloqueos activos según las reglas NO negociables.
        
        Returns:
            Lista de mensajes de bloqueo
        """
        bloqueos = []
        
        # Bloqueo: No pasar a Paso 3 sin PxQ recibido
        if paso >= 3 and (not item.pxq or not item.recibido_fecha):
            bloqueos.append("No se puede avanzar al Paso 3 sin PxQ recibido")
        
        # Bloqueo: No pasar a Paso 4 sin SOLPED autorizada
        if paso >= 4 and (item.status != "A" or not item.autorizada_fecha):
            bloqueos.append("No se puede avanzar al Paso 4 sin SOLPED autorizada")
        
        # Bloqueo: No facturar si % Avance < 100% o no hay VoBo
        if paso == 6:
            if item.avance_porcentaje is None or item.avance_porcentaje < 100:
                bloqueos.append("No se puede facturar si % Avance < 100%")
            if item.vobo is not True:
                bloqueos.append("No se puede facturar sin VoBo aprobado")
        
        # Bloqueo: Diferencias de valor ≠ 0
        if item.diferencia_valor is not None and item.diferencia_valor != 0:
            bloqueos.append(f"Bloqueo automático: Diferencia de valor = {item.diferencia_valor}")
        
        return bloqueos if bloqueos else ["Ninguno"]
    
    def _determinar_proxima_accion(self, item: ItemProyecto, paso: int, bloqueos: List[str]) -> Dict[str, str]:
        """
        Determina la próxima acción obligatoria.
        
        Returns:
            Dict con "accion" y "responsable"
        """
        if bloqueos and bloqueos != ["Ninguno"]:
            return {
                "accion": f"Resolver bloqueo: {bloqueos[0]}",
                "responsable": item.gestor or "Gestor del proyecto"
            }
        
        if paso == 1:
            return {
                "accion": "Completar datos mínimos del ítem (Registro, Descripción, Gestor)",
                "responsable": item.planeador or "Planeador"
            }
        
        elif paso == 2:
            if not item.recibido_fecha:
                return {
                    "accion": "Seguimiento de PxQ con Ecopetrol",
                    "responsable": item.gestor or "Gestor"
                }
            return {
                "accion": "Avanzar a Paso 3 (SAP/SOLPED)",
                "responsable": item.gestor or "Gestor"
            }
        
        elif paso == 3:
            if not item.autorizada_fecha:
                return {
                    "accion": "Seguimiento de autorización SOLPED en SAP",
                    "responsable": item.asignado or "Asignado SAP"
                }
            return {
                "accion": "Avanzar a Paso 4 (ODS/Documentación)",
                "responsable": item.gestor or "Gestor"
            }
        
        elif paso == 4:
            return {
                "accion": "Verificar ODS vigente y póliza entregada",
                "responsable": item.gestor or "Gestor"
            }
        
        elif paso == 5:
            if item.avance_porcentaje == 100:
                return {
                    "accion": "Avanzar a Paso 6 (Facturación)",
                    "responsable": item.gestor or "Gestor"
                }
            return {
                "accion": "Seguimiento de ejecución del servicio",
                "responsable": item.proveedor or "Proveedor"
            }
        
        elif paso == 6:
            if item.avance_porcentaje == 100 and item.vobo and item.valor_facturado:
                return {
                    "accion": "Proceso completado - Cerrar ítem",
                    "responsable": item.gestor or "Gestor"
                }
            return {
                "accion": "Completar facturación (VoBo, Valor, Fecha)",
                "responsable": item.gestor or "Gestor"
            }
        
        return {
            "accion": "Revisar estado del proceso",
            "responsable": item.gestor or "Gestor"
        }
    
    def _detectar_observaciones(self, item: ItemProyecto) -> List[str]:
        """
        Detecta inconsistencias y observaciones automáticas.
        
        Returns:
            Lista de observaciones
        """
        observaciones = []
        
        # 100% ejecutado sin facturar
        if item.avance_porcentaje == 100 and not item.valor_facturado:
            observaciones.append("Servicio 100% ejecutado pero sin facturar")
        
        # Avance incoherente con fechas
        if item.inicio_fecha and item.fin_fecha:
            if item.avance_porcentaje is not None and item.avance_porcentaje < 100:
                fecha_fin = item.fin_fecha.date() if isinstance(item.fin_fecha, datetime) else item.fin_fecha
                hoy = datetime.now().date()
                if hoy > fecha_fin:
                    observaciones.append("Fecha fin pasada pero avance < 100%")
        
        # Costos sin provisión
        if item.costo_total and item.costo_total > 0:
            if item.provision is None or item.provision == 0:
                observaciones.append("Costo total sin provisión registrada")
        
        # Proceso sin gestor
        if not item.gestor:
            observaciones.append("Proceso sin gestor asignado")
        
        return observaciones if observaciones else ["Ninguna"]

