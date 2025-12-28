"""
Script para analizar la estructura del Excel real del usuario.
Identifica columnas y muestra una fila de ejemplo para validar el mapeo.
"""

import pandas as pd
from pathlib import Path
import sys

def analyze_excel(excel_path: str):
    """
    Analiza el Excel y muestra su estructura.
    
    Args:
        excel_path: Ruta al archivo Excel
    """
    excel_file = Path(excel_path)
    
    if not excel_file.exists():
        print(f"ERROR: El archivo no existe: {excel_path}")
        return
    
    print(f"Analizando: {excel_file.name}")
    print("=" * 80)
    
    try:
        # Leer Excel
        excel_file_obj = pd.ExcelFile(excel_path, engine='openpyxl')
        
        print(f"\nHojas disponibles: {excel_file_obj.sheet_names}")
        
        # Intentar diferentes hojas
        for sheet_name in excel_file_obj.sheet_names:
            print(f"\n{'='*80}")
            print(f"Analizando hoja: {sheet_name}")
            print("=" * 80)
            
            try:
                # Leer sin header para ver las primeras filas
                df_raw = pd.read_excel(excel_path, sheet_name=sheet_name, 
                                       engine='openpyxl', header=None, nrows=10)
                
                print("\nPrimeras 10 filas (para identificar encabezados):")
                print("-" * 80)
                for idx in range(min(10, len(df_raw))):
                    row = df_raw.iloc[idx]
                    valores = [str(v)[:25] if pd.notna(v) else "" for v in row[:15]]
                    print(f"Fila {idx:2d}: {' | '.join(valores)}")
                
                # Buscar la fila de encabezados
                header_row = None
                for idx in range(min(5, len(df_raw))):
                    row = df_raw.iloc[idx]
                    non_empty = sum(1 for v in row if pd.notna(v) and str(v).strip())
                    if non_empty > 5:
                        header_row = idx
                        break
                
                if header_row is None:
                    header_row = 0
                
                print(f"\nUsando fila {header_row} como encabezados\n")
                
                # Leer con el header correcto
                df = pd.read_excel(excel_path, sheet_name=sheet_name, 
                                  engine='openpyxl', header=header_row)
                
                print(f"Dimensiones: {len(df)} filas x {len(df.columns)} columnas\n")
                
                # Mostrar nombres de columnas
                print("COLUMNAS ENCONTRADAS:")
                print("-" * 80)
                for i, col in enumerate(df.columns, 1):
                    print(f"{i:3d}. {col}")
                
                # Mostrar primera fila de datos
                if len(df) > 0:
                    print("\n" + "=" * 80)
                    print("PRIMERA FILA DE DATOS (ejemplo):")
                    print("-" * 80)
                    
                    primera_fila = df.iloc[0]
                    for col in df.columns:
                        valor = primera_fila[col]
                        if pd.notna(valor):
                            valor_str = str(valor)
                            if len(valor_str) > 60:
                                valor_str = valor_str[:57] + "..."
                            print(f"{col:40s} = {valor_str}")
                        else:
                            print(f"{col:40s} = <vacio>")
                    
                    # Guardar información para mapeo
                    print("\n" + "=" * 80)
                    print("INFORMACIÓN PARA MAPEO:")
                    print("-" * 80)
                    print(f"Hoja: {sheet_name}")
                    print(f"Header row: {header_row}")
                    print(f"Total filas de datos: {len(df)}")
                    
                    # Sugerir mapeo automático
                    sugerencias = sugerir_mapeo(df.columns.tolist())
                    if sugerencias:
                        print("\nSugerencias de mapeo:")
                        for excel_col, campo in sugerencias.items():
                            print(f"  '{excel_col}' -> {campo}")
                
            except Exception as e:
                print(f"Error al analizar hoja {sheet_name}: {e}")
                continue
        
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()


def sugerir_mapeo(columnas_excel):
    """
    Sugiere mapeo automático basado en palabras clave.
    """
    mapeo_sugerido = {}
    
    # Palabras clave para cada campo
    keywords = {
        'item': ['item', 'ítem', 'proyecto', 'id'],
        'registro_fecha': ['registro', 'fecha registro', 'fecha de registro'],
        'descripcion_alcance': ['descripción', 'descripcion', 'alcance', 'desc'],
        'gestor': ['gestor', 'responsable', 'gerente'],
        'planeador': ['planeador', 'planificador'],
        'solicitud_fecha': ['solicitud', 'fecha solicitud'],
        'pxq': ['pxq', 'pqx'],
        'enviado_fecha': ['enviado', 'fecha enviado'],
        'recibido_fecha': ['recibido', 'fecha recibido'],
        'solped_fecha': ['solped', 'fecha solped'],
        'asignado': ['asignado', 'asignado a'],
        'status': ['status', 'estado', 'estado solped'],
        'autorizada_fecha': ['autorizada', 'fecha autorizada', 'autorización'],
        'ods': ['ods'],
        'ods_numero': ['ods número', 'numero ods', 'número ods'],
        'ods_vigencia': ['vigencia', 'vigencia ods', 'fecha vigencia'],
        'poliza': ['póliza', 'poliza'],
        'poliza_entregada': ['póliza entregada', 'poliza entregada'],
        'proveedor': ['proveedor'],
        'costo_total': ['costo', 'costo total', 'valor', 'valor total'],
        'inicio_fecha': ['inicio', 'fecha inicio', 'inicio servicio'],
        'fin_fecha': ['fin', 'fecha fin', 'fin servicio'],
        'avance_porcentaje': ['avance', '% avance', 'porcentaje', '%'],
        'duracion_dias': ['duración', 'duracion', 'días', 'dias'],
        'vobo': ['vobo', 'vo bo', 'visto bueno'],
        'facturacion_fecha': ['facturación', 'facturacion', 'fecha facturación'],
        'valor_facturado': ['valor facturado', 'facturado', 'valor'],
        'estado_actual': ['estado', 'estado actual', 'estado proceso'],
    }
    
    for col_excel in columnas_excel:
        col_lower = str(col_excel).lower().strip()
        
        for campo, palabras_clave in keywords.items():
            for palabra in palabras_clave:
                if palabra in col_lower:
                    mapeo_sugerido[col_excel] = campo
                    break
            if col_excel in mapeo_sugerido:
                break
    
    return mapeo_sugerido


if __name__ == "__main__":
    # Ruta al Excel real
    excel_path = r"C:\Users\alvaro\Omia-SKF\data\Control & Seguimiento de Proyectos x.xlsx"
    
    if len(sys.argv) > 1:
        excel_path = sys.argv[1]
    
    analyze_excel(excel_path)

