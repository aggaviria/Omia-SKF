"""
Módulo para escritura de archivos Excel.
Actualiza valores preservando fórmulas y formato.
"""

import pandas as pd
from pathlib import Path
from typing import Dict, Any, Optional
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
import logging

from .schema import ItemProyecto, MapeoColumnas

logger = logging.getLogger(__name__)


class ExcelWriter:
    """Clase para escribir/actualizar archivos Excel preservando fórmulas."""
    
    def __init__(self, excel_path: str):
        """
        Inicializa el escritor con la ruta del archivo Excel.
        
        Args:
            excel_path: Ruta al archivo Excel (.xlsx)
        """
        self.excel_path = Path(excel_path)
        self.workbook = None
        self.sheet_name = None
        # Offset: fila 1 header, fila 2 fórmulas ocultas/skip; datos empiezan en fila 3 (index 2 basado en 1)
        self.data_start_row = 2  # índice 1-based donde inician datos
    
    def load_workbook(self, sheet_name: Optional[str] = None):
        """
        Carga el workbook de openpyxl para edición.
        
        Args:
            sheet_name: Nombre de la hoja (None = primera hoja)
        """
        if not self.excel_path.exists():
            raise FileNotFoundError(f"El archivo Excel no existe: {self.excel_path}")
        
        self.workbook = load_workbook(self.excel_path)
        
        if sheet_name is None:
            self.sheet_name = self.workbook.sheetnames[0]
        else:
            if sheet_name not in self.workbook.sheetnames:
                raise ValueError(f"La hoja '{sheet_name}' no existe en el Excel")
            self.sheet_name = sheet_name
        
        logger.info(f"Workbook cargado: {self.sheet_name}")
    
    def update_item(self, item: ItemProyecto, row_index: int):
        """
        Actualiza una fila específica del Excel con los datos del ítem.
        
        Args:
            item: ItemProyecto con los datos a actualizar
            row_index: Índice de la fila (0-indexed del DataFrame, +2 para Excel por header y skip)
        """
        if self.workbook is None:
            self.load_workbook()
        
        sheet = self.workbook[self.sheet_name]
        
        # Convertir item a diccionario
        item_dict = item.model_dump(exclude_none=True)
        
        # Buscar columnas por nombre
        header_row = 1  # Header está en fila 1 (0-indexed), pero saltamos fila 1, así que header real está en 0
        column_map = {}
        
        # Leer header para mapear columnas
        for col_idx, cell in enumerate(sheet[1], start=1):  # Fila 1 es el header
            col_name = str(cell.value) if cell.value else ""
            if col_name:
                column_map[col_name] = col_idx
        
        # Actualizar valores en la fila
        # row_index viene del DataFrame (0-indexed), pero en Excel:
        # - Fila 0: Header
        # - Fila 1: Fórmulas (skip)
        # - Fila 2+: Datos (row_index + 2)
        excel_row = row_index + 2
        
        for campo, valor in item_dict.items():
            if campo == 'id':
                continue  # No actualizar el ID
            
            # Buscar columna correspondiente
            col_idx = None
            for excel_col_name, mapped_field in MapeoColumnas.MAPEO.items():
                if mapped_field == campo:
                    # Buscar la columna en el Excel
                    for col_name, col_num in column_map.items():
                        if excel_col_name in col_name or col_name in excel_col_name:
                            col_idx = col_num
                            break
                    if col_idx:
                        break
            
            if col_idx:
                cell = sheet.cell(row=excel_row, column=col_idx)
                # Solo actualizar si no tiene fórmula
                if cell.data_type != 'f':  # 'f' = formula
                    cell.value = self._convert_to_excel_value(valor)
        
        logger.info(f"Fila {excel_row} actualizada")
    
    def append_item(self, item: ItemProyecto) -> int:
        """
        Agrega un nuevo ítem al final de la hoja de datos.
        Retorna el índice (0-based, relativo a los datos) donde quedó insertado.
        """
        if self.workbook is None:
            self.load_workbook()
        sheet = self.workbook[self.sheet_name]
        
        # Determinar la última fila de datos: asumimos que los datos no tienen filas en blanco intermedias
        last_row = sheet.max_row
        # Los datos inician en fila 3 (1-based), por lo que el índice 0-based es (last_row - 2)
        # Insertar una nueva fila al final
        insert_row = last_row + 1
        
        # Construir map de columnas
        header_map = {}
        for col_idx, cell in enumerate(sheet[1], start=1):
            col_name = str(cell.value) if cell.value else ""
            if col_name:
                header_map[col_name] = col_idx
        
        item_dict = item.model_dump(exclude_none=True)
        for campo, valor in item_dict.items():
            if campo == 'id':
                continue
            col_idx = None
            for excel_col_name, mapped_field in MapeoColumnas.MAPEO.items():
                if mapped_field == campo:
                    for col_name, col_num in header_map.items():
                        if excel_col_name in col_name or col_name in excel_col_name:
                            col_idx = col_num
                            break
                    if col_idx:
                        break
            if col_idx:
                cell = sheet.cell(row=insert_row, column=col_idx)
                # Evitar sobrescribir fórmulas si las hubiera en nuevas filas
                if cell.data_type != 'f':
                    cell.value = self._convert_to_excel_value(valor)
        
        # Índice 0-based relativo a datos (considerando fila 1 header y fila 2 fórmulas)
        return insert_row - 2
    
    def delete_item(self, row_index: int):
        """
        Elimina una fila de datos por índice 0-based (coincide con id del ítem).
        """
        if self.workbook is None:
            self.load_workbook()
        sheet = self.workbook[self.sheet_name]
        excel_row = row_index + 2
        # Proteger cabeceras
        if excel_row <= 2:
            raise ValueError("Índice de fila inválido para eliminar")
        sheet.delete_rows(excel_row, 1)
        logger.info(f"Fila {excel_row} eliminada")
    
    def _convert_to_excel_value(self, value: Any) -> Any:
        """
        Convierte un valor Python al formato apropiado para Excel.
        
        Args:
            value: Valor Python
        
        Returns:
            Valor para Excel
        """
        if value is None:
            return None
        
        if isinstance(value, bool):
            return "SI" if value else "NO"
        
        return value
    
    def save(self, output_path: Optional[str] = None):
        """
        Guarda el workbook modificado.
        
        Args:
            output_path: Ruta de salida (None = sobrescribir original)
        """
        if self.workbook is None:
            raise ValueError("No hay workbook cargado")
        
        save_path = Path(output_path) if output_path else self.excel_path
        
        self.workbook.save(save_path)
        logger.info(f"Excel guardado en: {save_path}")
    
    def close(self):
        """Cierra el workbook."""
        if self.workbook:
            self.workbook.close()
            self.workbook = None

