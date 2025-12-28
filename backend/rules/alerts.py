"""
Sistema de alertas y notificaciones.
Genera alertas automáticas según reglas de negocio.
"""

from typing import List, Dict, Any
from datetime import datetime, timedelta
from enum import Enum

try:
    from ..excel.schema import ItemProyecto
except ImportError:
    from excel.schema import ItemProyecto


class NivelAlerta(str, Enum):
    """Niveles de severidad de alertas."""
    CRITICA = "CRITICA"      # Rojo - Acción inmediata
    ALTA = "ALTA"            # Naranja - Atención urgente
    MEDIA = "MEDIA"          # Amarillo - Revisar pronto
    BAJA = "BAJA"            # Azul - Informativa
    INFO = "INFO"            # Verde - Informativa


class GeneradorAlertas:
    """Genera alertas automáticas para ítems del proceso."""
    
    def __init__(self):
        self.SLA_PASO_2 = 15  # días
        self.SLA_PASO_3 = 6   # días
    
    def generar_alertas(self, item: ItemProyecto) -> List[Dict[str, Any]]:
        """
        Genera todas las alertas relevantes para un ítem.
        
        Args:
            item: ItemProyecto a analizar
        
        Returns:
            Lista de alertas con nivel, mensaje y acción
        """
        alertas = []
        
        # Alertas de vencimientos
        alertas.extend(self._alertas_vencimientos(item))
        
        # Alertas de bloqueos
        alertas.extend(self._alertas_bloqueos(item))
        
        # Alertas de inconsistencias
        alertas.extend(self._alertas_inconsistencias(item))
        
        # Alertas de riesgo
        alertas.extend(self._alertas_riesgo(item))
        
        return alertas
    
    def _alertas_vencimientos(self, item: ItemProyecto) -> List[Dict[str, Any]]:
        """Genera alertas por vencimientos de SLA."""
        alertas = []
        hoy = datetime.now().date()
        
        # Paso 2 - PxQ vencido
        if item.solicitud_fecha and not item.recibido_fecha:
            fecha_solicitud = self._to_date(item.solicitud_fecha)
            dias = (hoy - fecha_solicitud).days
            
            if dias > self.SLA_PASO_2:
                alertas.append({
                    "nivel": NivelAlerta.CRITICA,
                    "titulo": "PxQ VENCIDO",
                    "mensaje": f"PxQ pendiente desde hace {dias} días (SLA: {self.SLA_PASO_2} días)",
                    "accion": "Contactar a Ecopetrol para seguimiento urgente",
                    "paso": 2
                })
            elif dias > 10:
                alertas.append({
                    "nivel": NivelAlerta.ALTA,
                    "titulo": "PxQ en Riesgo",
                    "mensaje": f"PxQ pendiente desde hace {dias} días, próximo a vencer",
                    "accion": "Seguimiento con Ecopetrol",
                    "paso": 2
                })
        
        # Paso 3 - SOLPED vencida
        if item.solped_fecha and not item.autorizada_fecha:
            fecha_solped = self._to_date(item.solped_fecha)
            dias = (hoy - fecha_solped).days
            
            if dias > self.SLA_PASO_3:
                alertas.append({
                    "nivel": NivelAlerta.CRITICA,
                    "titulo": "SOLPED VENCIDA",
                    "mensaje": f"SOLPED sin autorizar desde hace {dias} días (SLA: {self.SLA_PASO_3} días)",
                    "accion": "Seguimiento urgente en SAP con asignado",
                    "paso": 3
                })
            elif dias > 3:
                alertas.append({
                    "nivel": NivelAlerta.ALTA,
                    "titulo": "SOLPED en Riesgo",
                    "mensaje": f"SOLPED pendiente desde hace {dias} días",
                    "accion": "Seguimiento en SAP",
                    "paso": 3
                })
        
        return alertas
    
    def _alertas_bloqueos(self, item: ItemProyecto) -> List[Dict[str, Any]]:
        """Genera alertas por bloqueos activos."""
        alertas = []
        
        # Bloqueo: Diferencia de valor
        if item.diferencia_valor is not None and item.diferencia_valor != 0:
            alertas.append({
                "nivel": NivelAlerta.CRITICA,
                "titulo": "BLOQUEO: Diferencia de Valor",
                "mensaje": f"Diferencia de valor detectada: {item.diferencia_valor}",
                "accion": "Revisar y corregir diferencias antes de continuar",
                "paso": None
            })
        
        # Bloqueo: Paso 3 sin PxQ
        if item.solped_fecha and (not item.pxq or not item.recibido_fecha):
            alertas.append({
                "nivel": NivelAlerta.CRITICA,
                "titulo": "BLOQUEO: Paso 3 sin PxQ",
                "mensaje": "No se puede avanzar al Paso 3 sin PxQ recibido",
                "accion": "Completar recepción de PxQ antes de continuar",
                "paso": 3
            })
        
        # Bloqueo: Paso 4 sin SOLPED autorizada
        if (item.ods or item.ods_vigencia) and (item.status != "A" or not item.autorizada_fecha):
            alertas.append({
                "nivel": NivelAlerta.CRITICA,
                "titulo": "BLOQUEO: Paso 4 sin SOLPED autorizada",
                "mensaje": "No se puede avanzar al Paso 4 sin SOLPED autorizada",
                "accion": "Completar autorización SOLPED antes de continuar",
                "paso": 4
            })
        
        # Bloqueo: Facturación sin requisitos
        if item.facturacion_fecha:
            if item.avance_porcentaje is None or item.avance_porcentaje < 100:
                alertas.append({
                    "nivel": NivelAlerta.CRITICA,
                    "titulo": "BLOQUEO: Facturación sin 100% avance",
                    "mensaje": "No se puede facturar si % Avance < 100%",
                    "accion": "Completar ejecución al 100% antes de facturar",
                    "paso": 6
                })
            
            if item.vobo is not True:
                alertas.append({
                    "nivel": NivelAlerta.CRITICA,
                    "titulo": "BLOQUEO: Facturación sin VoBo",
                    "mensaje": "No se puede facturar sin VoBo aprobado",
                    "accion": "Obtener VoBo antes de facturar",
                    "paso": 6
                })
        
        return alertas
    
    def _alertas_inconsistencias(self, item: ItemProyecto) -> List[Dict[str, Any]]:
        """Genera alertas por inconsistencias en los datos."""
        alertas = []
        
        # 100% ejecutado sin facturar
        if item.avance_porcentaje == 100 and not item.valor_facturado:
            alertas.append({
                "nivel": NivelAlerta.ALTA,
                "titulo": "Servicio ejecutado sin facturar",
                "mensaje": "El servicio está 100% ejecutado pero no se ha facturado",
                "accion": "Proceder con facturación",
                "paso": 6
            })
        
        # Avance incoherente con fechas
        if item.inicio_fecha and item.fin_fecha:
            fecha_fin = self._to_date(item.fin_fecha)
            hoy = datetime.now().date()
            
            if item.avance_porcentaje is not None and item.avance_porcentaje < 100:
                if hoy > fecha_fin:
                    alertas.append({
                        "nivel": NivelAlerta.MEDIA,
                        "titulo": "Fecha fin pasada sin completar",
                        "mensaje": f"Fecha fin ({fecha_fin}) pasada pero avance es {item.avance_porcentaje}%",
                        "accion": "Actualizar fechas o avance del servicio",
                        "paso": 5
                    })
        
        # Costos sin provisión
        if item.costo_total and item.costo_total > 0:
            if item.provision is None or item.provision == 0:
                alertas.append({
                    "nivel": NivelAlerta.MEDIA,
                    "titulo": "Costo sin provisión",
                    "mensaje": f"Costo total ({item.costo_total}) sin provisión registrada",
                    "accion": "Registrar provisión correspondiente",
                    "paso": 5
                })
        
        # Proceso sin gestor
        if not item.gestor:
            alertas.append({
                "nivel": NivelAlerta.MEDIA,
                "titulo": "Proceso sin gestor asignado",
                "mensaje": "No hay gestor asignado al proyecto",
                "accion": "Asignar gestor responsable",
                "paso": 1
            })
        
        return alertas
    
    def _alertas_riesgo(self, item: ItemProyecto) -> List[Dict[str, Any]]:
        """Genera alertas de riesgo (amarillo)."""
        alertas = []
        hoy = datetime.now().date()
        
        # Ejecución con retraso
        if item.inicio_fecha and item.duracion_dias:
            fecha_inicio = self._to_date(item.inicio_fecha)
            dias_transcurridos = (hoy - fecha_inicio).days
            
            if dias_transcurridos > item.duracion_dias and item.avance_porcentaje != 100:
                alertas.append({
                    "nivel": NivelAlerta.ALTA,
                    "titulo": "Ejecución con retraso",
                    "mensaje": f"Ejecución lleva {dias_transcurridos} días (duración esperada: {item.duracion_dias})",
                    "accion": "Revisar estado de ejecución con proveedor",
                    "paso": 5
                })
        
        return alertas
    
    def _to_date(self, value: Any) -> datetime.date:
        """Convierte valor a date."""
        if isinstance(value, datetime):
            return value.date()
        if isinstance(value, str):
            try:
                return datetime.strptime(value, "%Y-%m-%d").date()
            except:
                pass
        if hasattr(value, 'date'):
            return value.date()
        return value

