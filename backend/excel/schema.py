"""
Schema para mapeo de columnas del Excel a objetos Python.
Define la estructura de datos esperada del archivo Excel.
Ajustado para la hoja 'CONTROL GCH-GLC' del Excel real.
"""

from typing import Optional
from datetime import datetime
from pydantic import BaseModel, Field, validator
from enum import Enum


class EstadoProceso(str, Enum):
    """Estados oficiales del proceso según especificación."""
    REGISTRADO = "REGISTRADO"
    PXQ_PENDIENTE = "PXQ_PENDIENTE"
    PXQ_RECIBIDO = "PXQ_RECIBIDO"
    SOLPED_PENDIENTE = "SOLPED_PENDIENTE"
    SOLPED_AUTORIZADA = "SOLPED_AUTORIZADA"
    ODS_VIGENTE = "ODS_VIGENTE"
    EN_EJECUCION = "EN_EJECUCION"
    SERVICIO_EJECUTADO = "SERVICIO_EJECUTADO"
    FACTURACION_PENDIENTE = "FACTURACION_PENDIENTE"
    FACTURADO = "FACTURADO"


class ItemProyecto(BaseModel):
    """
    Modelo de datos para un ítem/proyecto completo.
    Representa una fila del Excel con todos sus campos.
    """
    
    # Identificación
    id: Optional[int] = None  # Índice de la fila en Excel
    item: Optional[str] = None  # CARPETA
    registro_fecha: Optional[datetime] = None  # Recepción de la solicitud
    descripcion_alcance: Optional[str] = None  # ALCANCE DEL SERVICIO
    gestor: Optional[str] = None  # GESTOR ECOPETROL
    planeador: Optional[str] = None  # PLANEADOR OMIA SKF
    
    # Paso 2 - Gestión con Ecopetrol
    solicitud_fecha: Optional[datetime] = None  # Recepción de la solicitud
    pxq: Optional[str] = None  # PXQ
    enviado_fecha: Optional[datetime] = None  # Envió de alcance
    recibido_fecha: Optional[datetime] = None  # Aprobación de la Oferta
    
    # Paso 3 - SAP / SOLPED
    solped_fecha: Optional[datetime] = None  # Creacion de SOLPED
    solped_numero: Optional[str] = None  # N SOLPED 1
    asignado: Optional[str] = None  # SOLICITADO POR
    status: Optional[str] = None  # ESTADO (puede contener info de SOLPED)
    autorizada_fecha: Optional[datetime] = None  # Análisis Económico y Aprobación
    
    # Paso 4 - ODS / Documentación
    ods: Optional[str] = None  # N ODS
    ods_vigencia: Optional[datetime] = None  # Aprobación ODS
    poliza: Optional[str] = None
    poliza_entregada: Optional[bool] = None
    
    # Paso 5 - Ejecución del Servicio
    proveedor: Optional[str] = None  # Proveedor
    costo_total: Optional[float] = None  # Costo Total
    inicio_fecha: Optional[datetime] = None  # Fecha de Inicio Real de ODS
    fin_fecha: Optional[datetime] = None  # Fecha de Finalización Real de ODS
    avance_porcentaje: Optional[float] = Field(None, ge=0, le=100)  # % Avance de Ejecución
    duracion_dias: Optional[int] = None  # Duración
    
    # Paso 6 - Facturación
    vobo: Optional[bool] = None
    facturacion_fecha: Optional[datetime] = None  # Consolidado Soportes de Facturación
    valor_facturado: Optional[float] = None
    em: Optional[str] = None
    periodo: Optional[str] = None
    cvc: Optional[str] = None  # CVC
    
    # Campos calculados (del Excel)
    dias_transcurridos: Optional[int] = None  # Dias acumulado
    diferencia_valor: Optional[float] = None
    provision: Optional[float] = None
    
    # Estado actual (del Excel)
    estado_actual: Optional[str] = None  # ESTADO (texto del Excel)
    
    # Campos adicionales del Excel
    ot: Optional[str] = None  # OT
    especialidad: Optional[str] = None  # ESPECIALIDAD
    tipo_servicio: Optional[str] = None  # TIPO DE SERVICIO
    observaciones: Optional[str] = None  # OBSERVACIONES
    
    class Config:
        use_enum_values = True


class MapeoColumnas:
    """
    Mapeo de nombres de columnas del Excel a campos del modelo.
    Mapeo ajustado para la hoja 'CONTROL GCH-GLC' del Excel real.
    """
    
    # Mapeo para Excel real - hoja CONTROL GCH-GLC
    MAPEO = {
        # Paso 1 - Identificación
        'CARPETA': 'item',
        'Recepción de la\nsolicitud': 'registro_fecha',
        'Recepción de la solicitud': 'registro_fecha',
        'ALCANCE DEL SERVICIO': 'descripcion_alcance',
        'GESTOR ECOPETROL': 'gestor',
        'PLANEADOR \nOMIA  SKF': 'planeador',
        'PLANEADOR OMIA  SKF': 'planeador',
        
        # Paso 2 - Gestión con Ecopetrol
        'PXQ': 'pxq',
        'Envió de alcance\na Gerencia de\nDesarrollo': 'enviado_fecha',
        'Envió de alcance a Gerencia de Desarrollo': 'enviado_fecha',
        'Aprobación\nde la Oferta': 'recibido_fecha',
        'Aprobación de la Oferta': 'recibido_fecha',
        
        # Paso 3 - SAP / SOLPED
        'Creacion de SOLPED': 'solped_fecha',
        'Creación de SOLPED': 'solped_fecha',
        'N SOLPED 1': 'solped_numero',
        'N SOLPED 2': 'solped_numero_2',
        'Análisis Economico de\nla SOLPED y Aprobación': 'autorizada_fecha',
        'Análisis Economico de la SOLPED y Aprobación': 'autorizada_fecha',
        'SOLICITADO POR': 'asignado',
        'ESTADO': 'estado_actual',  # El estado del Excel
        
        # Paso 4 - ODS / Documentación
        'N ODS': 'ods',
        'ODS': 'ods',
        'Aprobación ODS': 'ods_vigencia',
        'Contratación del Servicio\nODS': 'ods_vigencia',
        'Contratación del Servicio ODS': 'ods_vigencia',
        
        # Paso 5 - Ejecución del Servicio
        'Proveedor': 'proveedor',
        'Costo Total': 'costo_total',
        'Fecha de Inicio Real de ODS': 'inicio_fecha',
        'Fecha de Finalización Real de ODS': 'fin_fecha',
        'Ejecución del Servicio': 'inicio_fecha',
        'Cierre del Servicio': 'fin_fecha',
        '% Avance de Ejecución ': 'avance_porcentaje',
        '% Avance de Ejecución': 'avance_porcentaje',
        'Avance Real': 'avance_porcentaje',
        'Duración': 'duracion_dias',
        'Dias Total': 'duracion_dias',
        'Dias acumulado': 'dias_transcurridos',
        'Dias acumulado ': 'dias_transcurridos',
        
        # Paso 6 - Facturación
        'Consolidado\nSoportes\nde Facturación': 'facturacion_fecha',
        'Consolidado Soportes de Facturación': 'facturacion_fecha',
        'Fin\nProceso de Seguimiento\ny Control': 'facturacion_fecha',
        'Fin Proceso de Seguimiento y Control': 'facturacion_fecha',
        'CVC': 'cvc',
        
        # Campos adicionales
        'OT': 'ot',
        'ESPECIALIDAD': 'especialidad',
        'TIPO DE SERVICIO': 'tipo_servicio',
        'OBSERVACIONES': 'observaciones',
    }
    
    @classmethod
    def normalizar_nombre_columna(cls, nombre_excel: str) -> str:
        """
        Normaliza el nombre de columna del Excel para el mapeo.
        Elimina espacios extra y convierte a formato estándar.
        Busca coincidencias parciales si no hay coincidencia exacta.
        """
        nombre_limpio = str(nombre_excel).strip()
        
        # Buscar coincidencia exacta primero
        if nombre_limpio in cls.MAPEO:
            return cls.MAPEO[nombre_limpio]
        
        # Buscar coincidencia parcial (sin saltos de línea)
        nombre_sin_saltos = nombre_limpio.replace('\n', ' ').replace('\r', ' ')
        nombre_normalizado = ' '.join(nombre_sin_saltos.split())
        
        if nombre_normalizado in cls.MAPEO:
            return cls.MAPEO[nombre_normalizado]
        
        # Si no hay mapeo, convertir a formato estándar
        return nombre_limpio.lower().replace(' ', '_').replace('\n', '_').replace('\r', '_')

