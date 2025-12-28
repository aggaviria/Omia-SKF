"""
Script para encontrar la estructura real de datos de proyectos en el Excel.
Busca filas que parezcan contener información de proyectos.
"""

import pandas as pd
from pathlib import Path

def find_project_structure(excel_path: str):
    """
    Busca la estructura de proyectos en el Excel.
    """
    excel_file = Path(excel_path)
    
    if not excel_file.exists():
        print(f"ERROR: El archivo no existe: {excel_path}")
        return
    
    print(f"Analizando: {excel_file.name}")
    print("=" * 80)
    
    try:
        # Leer Excel sin header para ver todo
        df_raw = pd.read_excel(excel_path, sheet_name='DATOS', 
                               engine='openpyxl', header=None)
        
        print(f"Dimensiones totales: {len(df_raw)} filas x {len(df_raw.columns)} columnas\n")
        
        # Mostrar todas las filas para identificar estructura
        print("Todas las filas (primeras 20):")
        print("-" * 80)
        for idx in range(min(20, len(df_raw))):
            row = df_raw.iloc[idx]
            valores = []
            for col_idx in range(min(15, len(row))):
                v = row.iloc[col_idx]
                if pd.notna(v):
                    v_str = str(v)[:20]
                else:
                    v_str = ""
                valores.append(v_str)
            print(f"Fila {idx:2d}: {' | '.join(valores)}")
        
        # Buscar filas que podrían ser proyectos
        # Criterios: tienen fechas, números, texto descriptivo
        print("\n" + "=" * 80)
        print("Buscando posibles filas de proyectos...")
        print("-" * 80)
        
        posibles_proyectos = []
        for idx in range(len(df_raw)):
            row = df_raw.iloc[idx]
            # Contar valores no vacíos
            non_empty = sum(1 for v in row if pd.notna(v) and str(v).strip())
            
            # Buscar indicadores de proyecto
            tiene_fecha = False
            tiene_numero = False
            tiene_texto = False
            
            for v in row:
                if pd.notna(v):
                    v_str = str(v)
                    # Verificar si es fecha
                    if isinstance(v, pd.Timestamp) or 'fecha' in v_str.lower() or '/' in v_str:
                        tiene_fecha = True
                    # Verificar si es número
                    try:
                        float(v_str.replace(',', '').replace('$', ''))
                        tiene_numero = True
                    except:
                        pass
                    # Verificar si es texto descriptivo
                    if len(v_str) > 10 and not v_str.replace('.', '').replace(',', '').isdigit():
                        tiene_texto = True
            
            if non_empty > 5 and (tiene_fecha or tiene_numero or tiene_texto):
                posibles_proyectos.append((idx, non_empty, tiene_fecha, tiene_numero, tiene_texto))
                if len(posibles_proyectos) <= 5:  # Mostrar primeras 5
                    print(f"Fila {idx}: {non_empty} valores, fecha={tiene_fecha}, num={tiene_numero}, texto={tiene_texto}")
                    # Mostrar valores de esta fila
                    valores_fila = [str(v)[:30] if pd.notna(v) else "" for v in row[:10]]
                    print(f"  Valores: {' | '.join(valores_fila)}")
        
        print(f"\nTotal de filas candidatas: {len(posibles_proyectos)}")
        
        # Intentar leer con diferentes configuraciones
        print("\n" + "=" * 80)
        print("Intentando leer con diferentes configuraciones de header:")
        print("-" * 80)
        
        for header_row in [0, 1, 2, 3]:
            try:
                df = pd.read_excel(excel_path, sheet_name='DATOS', 
                                  engine='openpyxl', header=header_row)
                print(f"\nHeader en fila {header_row}:")
                print(f"  Columnas: {list(df.columns[:10])}")
                if len(df) > 0:
                    print(f"  Primera fila de datos:")
                    primera = df.iloc[0]
                    for col in df.columns[:5]:
                        v = primera[col]
                        if pd.notna(v):
                            print(f"    {col}: {str(v)[:40]}")
            except Exception as e:
                print(f"  Error: {e}")
        
        # Buscar en otras hojas
        excel_file_obj = pd.ExcelFile(excel_path, engine='openpyxl')
        print("\n" + "=" * 80)
        print("Revisando otras hojas:")
        print("-" * 80)
        
        for sheet in excel_file_obj.sheet_names:
            if sheet != 'DATOS':
                try:
                    df_sheet = pd.read_excel(excel_path, sheet_name=sheet, 
                                           engine='openpyxl', nrows=5)
                    print(f"\nHoja '{sheet}': {len(df_sheet)} filas, {len(df_sheet.columns)} columnas")
                    if len(df_sheet.columns) > 0:
                        print(f"  Columnas: {list(df_sheet.columns[:5])}")
                except:
                    print(f"\nHoja '{sheet}': Error al leer")
        
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    excel_path = r"C:\Users\alvaro\Omia-SKF\data\Control & Seguimiento de Proyectos x.xlsx"
    find_project_structure(excel_path)

