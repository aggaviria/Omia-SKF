"""
Script para analizar la estructura del Excel real.
Identifica columnas y muestra una fila de ejemplo.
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
        print(f"Usando hoja: {excel_file_obj.sheet_names[0]}\n")
        
        # Intentar leer con diferentes configuraciones de header
        # Primero, leer sin header para ver las primeras filas
        df_raw = pd.read_excel(excel_path, sheet_name=excel_file_obj.sheet_names[0], 
                               engine='openpyxl', header=None, nrows=10)
        
        print("Primeras 10 filas (para identificar encabezados):")
        print("-" * 80)
        for idx, row in df_raw.iterrows():
            valores = [str(v)[:30] if pd.notna(v) else "" for v in row[:10]]
            print(f"Fila {idx}: {' | '.join(valores)}")
        
        print("\n" + "=" * 80)
        print("Buscando fila de encabezados...")
        print("-" * 80)
        
        # Buscar la fila que parece tener encabezados (no vacíos, texto descriptivo)
        header_row = None
        for idx in range(min(10, len(df_raw))):
            row = df_raw.iloc[idx]
            non_empty = sum(1 for v in row if pd.notna(v) and str(v).strip())
            if non_empty > 5:  # Si tiene más de 5 valores no vacíos, podría ser header
                print(f"Fila {idx} tiene {non_empty} valores no vacios")
                header_row = idx
                break
        
        if header_row is None:
            header_row = 0
        
        print(f"\nUsando fila {header_row} como encabezados\n")
        
        # Leer con el header correcto
        df = pd.read_excel(excel_path, sheet_name=excel_file_obj.sheet_names[0], 
                          engine='openpyxl', header=header_row)
        
        print(f"Dimensiones: {len(df)} filas x {len(df.columns)} columnas\n")
        
        # Mostrar nombres de columnas
        print("COLUMNAS ENCONTRADAS:")
        print("-" * 80)
        for i, col in enumerate(df.columns, 1):
            print(f"{i:3d}. {col}")
        
        print("\n" + "=" * 80)
        print("PRIMERA FILA (ejemplo):")
        print("-" * 80)
        
        if len(df) > 0:
            primera_fila = df.iloc[0]
            for col in df.columns:
                valor = primera_fila[col]
                # Truncar valores largos
                if pd.notna(valor):
                    valor_str = str(valor)
                    if len(valor_str) > 50:
                        valor_str = valor_str[:47] + "..."
                    print(f"{col:40s} = {valor_str}")
                else:
                    print(f"{col:40s} = <vacio>")
        
        print("\n" + "=" * 80)
        print("TIPOS DE DATOS:")
        print("-" * 80)
        for col in df.columns:
            dtype = df[col].dtype
            print(f"{col:40s} = {dtype}")
        
        print("\n" + "=" * 80)
        print("SUGERENCIAS DE MAPEO:")
        print("-" * 80)
        
        # Intentar mapear automáticamente
        sugerencias = sugerir_mapeo(df.columns.tolist())
        for col_excel, campo_sugerido in sugerencias.items():
            print(f"{col_excel:40s} -> {campo_sugerido}")
        
        return df
        
    except Exception as e:
        print(f"ERROR al leer Excel: {e}")
        import traceback
        traceback.print_exc()
        return None

def sugerir_mapeo(columnas_excel):
    """
    Sugiere mapeo de columnas basado en palabras clave.
    """
    sugerencias = {}
    
    # Palabras clave para cada campo
    keywords = {
        'item': ['item', 'ítem', 'itm'],
        'registro_fecha': ['registro', 'fecha registro', 'fecha de registro'],
        'descripcion_alcance': ['descripción', 'descripcion', 'alcance', 'descripción del alcance'],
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
        'ods_vigencia': ['ods vigencia', 'vigencia ods', 'vigencia'],
        'poliza': ['póliza', 'poliza'],
        'poliza_entregada': ['póliza entregada', 'poliza entregada'],
        'proveedor': ['proveedor'],
        'costo_total': ['costo total', 'costo', 'valor total'],
        'inicio_fecha': ['inicio', 'fecha inicio'],
        'fin_fecha': ['fin', 'fecha fin', 'final'],
        'avance_porcentaje': ['avance', '% avance', 'porcentaje', 'porcentaje avance'],
        'duracion_dias': ['duración', 'duracion', 'días', 'dias'],
        'vobo': ['vobo', 'vob', 'aprobado'],
        'facturacion_fecha': ['facturación', 'facturacion', 'fecha facturación'],
        'valor_facturado': ['valor', 'valor facturado', 'facturado'],
        'em': ['em'],
        'periodo': ['período', 'periodo'],
        'cvc': ['cvc'],
        'dias_transcurridos': ['días', 'dias', 'días transcurridos'],
        'diferencia_valor': ['diferencia', 'diferencia valor'],
        'provision': ['provisión', 'provision'],
        'estado_actual': ['estado', 'estado actual']
    }
    
    for col in columnas_excel:
        col_lower = str(col).lower().strip()
        encontrado = False
        
        for campo, palabras_clave in keywords.items():
            for palabra in palabras_clave:
                if palabra in col_lower:
                    sugerencias[col] = campo
                    encontrado = True
                    break
            if encontrado:
                break
        
        if not encontrado:
            sugerencias[col] = f"<sin mapeo> ({col_lower.replace(' ', '_')})"
    
    return sugerencias

if __name__ == "__main__":
    # Buscar Excel en diferentes ubicaciones
    posibles_rutas = [
        "../data/Control & Seguimiento de Proyectos x.xlsx",
        "../../data/Control & Seguimiento de Proyectos x.xlsx",
        "data/Control & Seguimiento de Proyectos x.xlsx",
        r"C:\Users\alvaro\Omia-SKF\data\Control & Seguimiento de Proyectos x.xlsx"
    ]
    
    excel_path = None
    for ruta in posibles_rutas:
        if Path(ruta).exists():
            excel_path = ruta
            break
    
    if not excel_path:
        print("ERROR: No se encontro el archivo Excel.")
        print("Buscando en:")
        for ruta in posibles_rutas:
            print(f"   - {ruta}")
        print("\nPor favor, proporciona la ruta completa del Excel:")
        excel_path = input("Ruta: ").strip()
    
    if excel_path:
        analyze_excel(excel_path)
    else:
        print("ERROR: No se proporciono ruta del Excel")

