"""
Analiza específicamente la hoja CONTROL GCH-GLC que contiene los datos de proyectos.
"""

import pandas as pd
from pathlib import Path

def analyze_control_sheet(excel_path: str):
    """
    Analiza la hoja CONTROL GCH-GLC en detalle.
    """
    excel_file = Path(excel_path)
    
    if not excel_file.exists():
        print(f"ERROR: El archivo no existe: {excel_path}")
        return
    
    print("Analizando hoja 'CONTROL GCH-GLC'")
    print("=" * 80)
    
    try:
        # Leer las primeras filas sin header para identificar estructura
        df_raw = pd.read_excel(excel_path, sheet_name='CONTROL GCH-GLC', 
                               engine='openpyxl', header=None, nrows=5)
        
        print("\nPrimeras 5 filas (sin procesar):")
        print("-" * 80)
        for idx in range(len(df_raw)):
            row = df_raw.iloc[idx]
            print(f"\nFila {idx}:")
            for col_idx in range(min(20, len(row))):
                v = row.iloc[col_idx]
                if pd.notna(v):
                    print(f"  Col {col_idx}: {str(v)[:60]}")
        
        # La fila 0 parece tener fórmulas/referencias, la fila 2 tiene datos
        # Intentar leer con header en fila 0 pero saltar fila 1
        print("\n" + "=" * 80)
        print("Leyendo con header en fila 0 (saltando fila 1):")
        print("-" * 80)
        
        df = pd.read_excel(excel_path, sheet_name='CONTROL GCH-GLC', 
                          engine='openpyxl', header=0, skiprows=[1])
        
        print(f"Dimensiones: {len(df)} filas x {len(df.columns)} columnas\n")
        
        # Mostrar todas las columnas
        print("COLUMNAS ENCONTRADAS:")
        print("-" * 80)
        for i, col in enumerate(df.columns, 1):
            print(f"{i:3d}. {col}")
        
        # Mostrar primeras 3 filas de datos reales
        print("\n" + "=" * 80)
        print("PRIMERAS 3 FILAS DE DATOS:")
        print("-" * 80)
        
        for row_idx in range(min(3, len(df))):
            print(f"\n--- FILA {row_idx} ---")
            row = df.iloc[row_idx]
            for col in df.columns[:30]:  # Primeras 30 columnas
                valor = row[col]
                if pd.notna(valor):
                    valor_str = str(valor)
                    if len(valor_str) > 50:
                        valor_str = valor_str[:47] + "..."
                    print(f"  {col:40s} = {valor_str}")
        
        # Identificar columnas clave
        print("\n" + "=" * 80)
        print("COLUMNAS CLAVE IDENTIFICADAS:")
        print("-" * 80)
        
        columnas_clave = {
            'item': ['CARPETA', 'Ítem', 'Item'],
            'estado': ['ESTADO'],
            'pxq': ['PXQ'],
            'gestor': ['GESTOR ECOPETROL', 'Gestor Ecopetrol'],
            'planeador': ['PLANEADOR', 'Planeador'],
            'descripcion': ['ALCANCE DEL SERVICIO', 'Descripción', 'Alcance'],
            'solicitud': ['Recepción de la solicitud', 'Recepción'],
            'solped': ['Creacion de SOLPED', 'Creación SOLPED', 'N SOLPED'],
            'ods': ['N ODS', 'ODS'],
            'avance': ['% Avance de Ejecución', 'Avance Real', '% Avance'],
            'proveedor': ['Proveedor'],
            'costo': ['Costo Total'],
            'duracion': ['Duración'],
        }
        
        mapeo_encontrado = {}
        for campo, posibles_nombres in columnas_clave.items():
            for col in df.columns:
                col_str = str(col).strip()
                for nombre in posibles_nombres:
                    if nombre.lower() in col_str.lower():
                        mapeo_encontrado[campo] = col_str
                        print(f"  {campo:20s} -> {col_str}")
                        break
                if campo in mapeo_encontrado:
                    break
        
        # Guardar mapeo sugerido
        print("\n" + "=" * 80)
        print("MAPEO SUGERIDO PARA schema.py:")
        print("-" * 80)
        print("\nMAPEO = {")
        for campo, col_excel in mapeo_encontrado.items():
            print(f"    '{col_excel}': '{campo}',")
        print("}")
        
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    excel_path = r"C:\Users\alvaro\Omia-SKF\data\Control & Seguimiento de Proyectos x.xlsx"
    analyze_control_sheet(excel_path)
