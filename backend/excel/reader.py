"""
Módulo para lectura de archivos Excel.
Preserva fórmulas y lee valores calculados.
Ajustado para leer la hoja 'CONTROL GCH-GLC' del Excel real.
"""

import pandas as pd
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime
import logging

from .schema import ItemProyecto, MapeoColumnas

logger = logging.getLogger(__name__)


class ExcelReader:
    """Clase para leer archivos Excel y convertirlos a objetos ItemProyecto."""
    
    def __init__(self, excel_path: str):
        """
        Inicializa el lector con la ruta del archivo Excel.
        
        Args:
            excel_path: Ruta al archivo Excel (.xlsx)
        """
        self.excel_path = Path(excel_path)
        if not self.excel_path.exists():
            raise FileNotFoundError(f"El archivo Excel no existe: {excel_path}")
        
        self.df: Optional[pd.DataFrame] = None
        self.workbook = None
    
    def load(self, sheet_name: Optional[str] = None, skip_rows: Optional[list] = None) -> pd.DataFrame:
        """
        Carga el archivo Excel en un DataFrame de pandas.
        
        Args:
            sheet_name: Nombre de la hoja a leer (None = buscar 'CONTROL GCH-GLC')
            skip_rows: Lista de filas a saltar (ej: [1] para saltar la fila 1)
        
        Returns:
            DataFrame con los datos del Excel
        """
        try:
            # Leer con openpyxl para preservar fórmulas si es necesario
            self.workbook = pd.ExcelFile(self.excel_path, engine='openpyxl')
            
            if sheet_name is None:
                # Buscar hoja 'CONTROL GCH-GLC' o usar la primera
                if 'CONTROL GCH-GLC' in self.workbook.sheet_names:
                    sheet_name = 'CONTROL GCH-GLC'
                    skip_rows = [1]  # Saltar fila 1 que tiene fórmulas
                else:
                    sheet_name = self.workbook.sheet_names[0]
            elif sheet_name == 'CONTROL GCH-GLC' and skip_rows is None:
                skip_rows = [1]  # Saltar fila 1 que tiene fórmulas
            
            # Leer datos
            read_params = {
                'sheet_name': sheet_name,
                'engine': 'openpyxl'
            }
            
            if skip_rows:
                read_params['skiprows'] = skip_rows
            
            self.df = pd.read_excel(self.excel_path, **read_params)
            
            logger.info(f"Excel cargado: {len(self.df)} filas, {len(self.df.columns)} columnas (hoja: {sheet_name})")
            return self.df
            
        except Exception as e:
            logger.error(f"Error al cargar Excel: {e}")
            raise
    
    def parse_to_items(self) -> List[ItemProyecto]:
        """
        Convierte el DataFrame a una lista de objetos ItemProyecto.
        
        Returns:
            Lista de ItemProyecto
        """
        if self.df is None:
            self.load()
        
        items = []
        
        for idx, row in self.df.iterrows():
            try:
                item_dict = self._row_to_dict(row, idx)
                item = ItemProyecto(**item_dict)
                items.append(item)
            except Exception as e:
                logger.warning(f"Error al parsear fila {idx}: {e}")
                continue
        
        logger.info(f"Parseados {len(items)} ítems correctamente")
        return items
    
    def _row_to_dict(self, row: pd.Series, index: int) -> Dict[str, Any]:
        """
        Convierte una fila del DataFrame a un diccionario compatible con ItemProyecto.
        
        Args:
            row: Fila del DataFrame
            index: Índice de la fila
        
        Returns:
            Diccionario con los datos del ítem
        """
        item_dict = {'id': index}
        
        # Mapear cada columna del Excel
        for col_name in row.index:
            campo = MapeoColumnas.normalizar_nombre_columna(str(col_name))
            valor = row[col_name]
            
            # Convertir valores según el tipo esperado
            valor_convertido = self._convert_value(valor, campo)
            
            if valor_convertido is not None:
                item_dict[campo] = valor_convertido
        
        return item_dict
    
    def _convert_value(self, value: Any, campo: str) -> Any:
        """
        Convierte valores del Excel al tipo correcto.
        
        Args:
            value: Valor del Excel
            campo: Nombre del campo destino
        
        Returns:
            Valor convertido o None
        """
        # Manejar NaN y valores vacíos
        if pd.isna(value) or value == '':
            return None
        
        # Fechas
        if 'fecha' in campo or campo in ['registro_fecha', 'solicitud_fecha', 
                                         'enviado_fecha', 'recibido_fecha',
                                         'solped_fecha', 'autorizada_fecha',
                                         'ods_vigencia', 'inicio_fecha', 
                                         'fin_fecha', 'facturacion_fecha']:
            return self._parse_date(value)
        
        # Booleanos
        if campo in ['poliza_entregada', 'vobo']:
            return self._parse_bool(value)
        
        # Números
        if campo in ['costo_total', 'avance_porcentaje', 'valor_facturado',
                     'diferencia_valor', 'provision']:
            return self._parse_float(value)
        
        if campo in ['duracion_dias', 'dias_transcurridos']:
            return self._parse_int(value)
        
        # Strings
        return str(value).strip() if value else None
    
    def _parse_date(self, value: Any) -> Optional[datetime]:
        """Convierte valor a datetime."""
        if pd.isna(value):
            return None
        
        if isinstance(value, datetime):
            return value
        
        if isinstance(value, pd.Timestamp):
            return value.to_pydatetime()
        
        try:
            return pd.to_datetime(value).to_pydatetime()
        except:
            return None
    
    def _parse_bool(self, value: Any) -> Optional[bool]:
        """Convierte valor a booleano."""
        if pd.isna(value):
            return None
        
        if isinstance(value, bool):
            return value
        
        valor_str = str(value).upper().strip()
        if valor_str in ['SI', 'SÍ', 'YES', 'TRUE', '1', 'X', '✓']:
            return True
        if valor_str in ['NO', 'FALSE', '0', '']:
            return False
        
        return None
    
    def _parse_float(self, value: Any) -> Optional[float]:
        """Convierte valor a float."""
        if pd.isna(value):
            return None
        
        try:
            return float(value)
        except:
            return None
    
    def _parse_int(self, value: Any) -> Optional[int]:
        """Convierte valor a int."""
        if pd.isna(value):
            return None
        
        try:
            return int(float(value))
        except:
            return None
    
    def get_dataframe(self) -> pd.DataFrame:
        """Retorna el DataFrame cargado."""
        if self.df is None:
            self.load()
        return self.df
    
    def get_sheet_names(self) -> List[str]:
        """Retorna los nombres de las hojas del Excel."""
        if self.workbook is None:
            self.workbook = pd.ExcelFile(self.excel_path, engine='openpyxl')
        return self.workbook.sheet_names

