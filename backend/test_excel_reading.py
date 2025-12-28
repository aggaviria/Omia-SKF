"""
Script de prueba para validar la lectura de una fila del Excel real.
"""

import sys
from pathlib import Path

# Agregar el directorio backend al path
backend_path = Path(__file__).parent
sys.path.insert(0, str(backend_path))

from excel.reader import ExcelReader
from excel.schema import ItemProyecto
from rules.flow import AnalizadorFlujo
from rules.alerts import GeneradorAlertas

def test_read_row():
    """Prueba la lectura y análisis de una fila del Excel."""
    
    excel_path = r"C:\Users\alvaro\Omia-SKF\data\Control & Seguimiento de Proyectos x.xlsx"
    
    print("=" * 80)
    print("PRUEBA DE LECTURA DE EXCEL REAL")
    print("=" * 80)
    
    try:
        # Leer Excel
        reader = ExcelReader(excel_path)
        reader.load(sheet_name='CONTROL GCH-GLC', skip_rows=[1])
        
        print(f"\n[OK] Excel cargado: {len(reader.df)} filas")
        
        # Parsear a ítems
        items = reader.parse_to_items()
        print(f"[OK] Items parseados: {len(items)}")
        
        if len(items) == 0:
            print("[ERROR] No se encontraron items")
            return
        
        # Analizar primera fila
        item = items[0]
        print(f"\n{'='*80}")
        print(f"ANÁLISIS DE LA PRIMERA FILA (Ítem: {item.item})")
        print(f"{'='*80}\n")
        
        # Mostrar datos del ítem
        print("DATOS DEL ÍTEM:")
        print("-" * 80)
        item_dict = item.model_dump(exclude_none=True)
        for key, value in item_dict.items():
            if value is not None:
                print(f"  {key:30s} = {value}")
        
        # Analizar con el flujo
        analizador = AnalizadorFlujo()
        analisis = analizador.analizar(item)
        
        print(f"\n{'='*80}")
        print("ANÁLISIS DEL FLUJO:")
        print(f"{'='*80}\n")
        print(f"Estado Real: {analisis['estado_real']}")
        print(f"Paso Actual: {analisis['paso_actual']}")
        print(f"\nCumplimiento de Tiempos:")
        for paso, estado in analisis['cumplimiento_tiempos'].items():
            print(f"  {paso}: {estado}")
        print(f"\nBloqueos Activos:")
        for bloqueo in analisis['bloqueos_activos']:
            print(f"  - {bloqueo}")
        print(f"\nPróxima Acción:")
        print(f"  Qué: {analisis['proxima_accion']['accion']}")
        print(f"  Quién: {analisis['proxima_accion']['responsable']}")
        print(f"\nObservaciones:")
        for obs in analisis['observaciones']:
            print(f"  - {obs}")
        
        # Generar alertas
        generador = GeneradorAlertas()
        alertas = generador.generar_alertas(item)
        
        print(f"\n{'='*80}")
        print(f"ALERTAS GENERADAS: {len(alertas)}")
        print(f"{'='*80}\n")
        for alerta in alertas:
            print(f"  [{alerta['nivel']}] {alerta['titulo']}")
            print(f"      {alerta['mensaje']}")
            print(f"      Acción: {alerta['accion']}")
            print()
        
        print(f"\n{'='*80}")
        print("[OK] PRUEBA COMPLETADA EXITOSAMENTE")
        print(f"{'='*80}\n")
        
    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    test_read_row()

