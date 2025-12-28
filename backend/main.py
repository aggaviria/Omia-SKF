"""
FastAPI application principal.
API REST para el sistema de control de proyectos.
"""

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from typing import List, Dict, Any, Optional
from pathlib import Path
import logging

from excel.reader import ExcelReader
from excel.writer import ExcelWriter
from excel.schema import ItemProyecto
from rules.flow import AnalizadorFlujo
from rules.alerts import GeneradorAlertas

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Inicializar FastAPI
app = FastAPI(
    title="Sistema de Control de Proyectos",
    description="API para gestión de proyectos de mantenimiento",
    version="1.0.0"
)

# CORS - Permitir acceso desde frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # En producción, especificar dominios
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rutas estáticas para frontend
frontend_path = Path(__file__).parent.parent / "frontend"
if frontend_path.exists():
    app.mount("/static", StaticFiles(directory=str(frontend_path)), name="static")

# Configuración - Ruta al Excel real
EXCEL_PATH = Path(__file__).parent.parent / "data" / "Control & Seguimiento de Proyectos x.xlsx"
EXCEL_PATH.parent.mkdir(parents=True, exist_ok=True)

# Instancias globales
analizador = AnalizadorFlujo()
generador_alertas = GeneradorAlertas()
items_cache: List[ItemProyecto] = []


@app.on_event("startup")
async def startup_event():
    """Carga el Excel al iniciar la aplicación."""
    global items_cache
    try:
        if EXCEL_PATH.exists():
            logger.info(f"Cargando Excel desde: {EXCEL_PATH}")
            reader = ExcelReader(str(EXCEL_PATH))
            reader.load(sheet_name='CONTROL GCH-GLC', skip_rows=[1])
            items_cache = reader.parse_to_items()
            logger.info(f"Cargados {len(items_cache)} ítems")
        else:
            logger.warning(f"Excel no encontrado en: {EXCEL_PATH}")
            items_cache = []
    except Exception as e:
        logger.error(f"Error al cargar Excel: {e}")
        import traceback
        traceback.print_exc()
        items_cache = []


@app.get("/")
async def root():
    """Endpoint raíz - redirige a documentación."""
    return {
        "message": "Sistema de Control de Proyectos API",
        "version": "1.0.0",
        "excel_path": str(EXCEL_PATH),
        "items_loaded": len(items_cache),
        "endpoints": {
            "items": "/api/items",
            "dashboard": "/api/dashboard/stats",
            "docs": "/docs"
        }
    }


@app.get("/api/items", response_model=List[Dict[str, Any]])
async def get_items(
    estado: Optional[str] = None,
    gestor: Optional[str] = None,
    proveedor: Optional[str] = None,
    item: Optional[str] = None
):
    """
    Obtiene todos los ítems con análisis completo.
    
    Query params:
    - estado: Filtrar por estado
    - gestor: Filtrar por gestor
    - proveedor: Filtrar por proveedor
    - item: Filtrar por código/nombre de ítem (parcial, insensible a mayúsculas)
    """
    try:
        # Aplicar filtros
        items_filtrados = items_cache
        
        if estado:
            items_filtrados = [i for i in items_filtrados if i.estado_actual == estado]
        
        if gestor:
            items_filtrados = [i for i in items_filtrados if i.gestor and gestor.lower() in i.gestor.lower()]
        
        if proveedor:
            items_filtrados = [i for i in items_filtrados if i.proveedor and proveedor.lower() in i.proveedor.lower()]
        
        if item:
            term = item.lower()
            items_filtrados = [i for i in items_filtrados if i.item and term in i.item.lower()]
        
        # Analizar cada ítem
        resultados = []
        for item in items_filtrados:
            analisis = analizador.analizar(item)
            alertas = generador_alertas.generar_alertas(item)
            
            resultado = {
                **item.model_dump(exclude_none=True),
                "analisis": analisis,
                "alertas": alertas
            }
            resultados.append(resultado)
        
        return resultados
    
    except Exception as e:
        logger.error(f"Error al obtener ítems: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/items/{item_id}", response_model=Dict[str, Any])
async def get_item(item_id: int):
    """Obtiene el detalle completo de un ítem específico."""
    try:
        if item_id < 0 or item_id >= len(items_cache):
            raise HTTPException(status_code=404, detail="Ítem no encontrado")
        
        item = items_cache[item_id]
        analisis = analizador.analizar(item)
        alertas = generador_alertas.generar_alertas(item)
        
        return {
            **item.model_dump(exclude_none=True),
            "analisis": analisis,
            "alertas": alertas
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al obtener ítem {item_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/items/{item_id}/update")
async def update_item(item_id: int, updates: Dict[str, Any]):
    """
    Actualiza un ítem específico.
    Valida reglas antes de permitir cambios.
    """
    try:
        if item_id < 0 or item_id >= len(items_cache):
            raise HTTPException(status_code=404, detail="Ítem no encontrado")
        
        item_actual = items_cache[item_id]
        
        # Crear copia del ítem con actualizaciones
        item_dict = item_actual.model_dump()
        item_dict.update(updates)
        
        # Validar que el nuevo estado sea válido
        item_nuevo = ItemProyecto(**item_dict)
        analisis = analizador.analizar(item_nuevo)
        
        # Verificar bloqueos
        if analisis["bloqueos_activos"] and analisis["bloqueos_activos"] != ["Ninguno"]:
            raise HTTPException(
                status_code=400,
                detail=f"No se puede actualizar: {analisis['bloqueos_activos'][0]}"
            )
        
        # Actualizar en cache
        items_cache[item_id] = item_nuevo
        
        # Actualizar Excel
        try:
            writer = ExcelWriter(str(EXCEL_PATH))
            writer.load_workbook(sheet_name='CONTROL GCH-GLC')
            writer.update_item(item_nuevo, item_id)
            writer.save()
            writer.close()
            logger.info(f"Ítem {item_id} actualizado en Excel")
        except Exception as e:
            logger.error(f"Error al actualizar Excel: {e}")
            # Revertir cambio en cache
            items_cache[item_id] = item_actual
            raise HTTPException(status_code=500, detail=f"Error al guardar en Excel: {e}")
        
        # Retornar ítem actualizado con análisis
        alertas = generador_alertas.generar_alertas(item_nuevo)
        
        return {
            **item_nuevo.model_dump(exclude_none=True),
            "analisis": analisis,
            "alertas": alertas,
            "mensaje": "Ítem actualizado correctamente"
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al actualizar ítem {item_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/items")
async def create_item(payload: Dict[str, Any]):
    """
    Crea un nuevo ítem en memoria y en el Excel.
    """
    try:
        # Construir modelo (id provisional al final)
        nuevo_item = ItemProyecto(**payload)
        
        # Añadir a Excel primero
        try:
            writer = ExcelWriter(str(EXCEL_PATH))
            writer.load_workbook(sheet_name='CONTROL GCH-GLC')
            row_index = writer.append_item(nuevo_item)
            writer.save()
            writer.close()
        except Exception as e:
            logger.error(f"Error al crear ítem en Excel: {e}")
            raise HTTPException(status_code=500, detail=f"Error al guardar en Excel: {e}")
        
        # Actualizar cache y asignar id consistente con índice
        global items_cache
        # Recargar desde Excel para mantener coherencia de índices
        reader = ExcelReader(str(EXCEL_PATH))
        reader.load(sheet_name='CONTROL GCH-GLC', skip_rows=[1])
        items_cache = reader.parse_to_items()
        creado = items_cache[row_index]
        analisis = analizador.analizar(creado)
        alertas = generador_alertas.generar_alertas(creado)
        
        return {
            **creado.model_dump(exclude_none=True),
            "analisis": analisis,
            "alertas": alertas,
            "mensaje": "Ítem creado correctamente"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al crear ítem: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/items/{item_id}")
async def delete_item(item_id: int):
    """
    Elimina un ítem por índice tanto en memoria como en el Excel.
    """
    try:
        if item_id < 0 or item_id >= len(items_cache):
            raise HTTPException(status_code=404, detail="Ítem no encontrado")
        
        # Eliminar en Excel
        try:
            writer = ExcelWriter(str(EXCEL_PATH))
            writer.load_workbook(sheet_name='CONTROL GCH-GLC')
            writer.delete_item(item_id)
            writer.save()
            writer.close()
        except Exception as e:
            logger.error(f"Error al eliminar en Excel: {e}")
            raise HTTPException(status_code=500, detail=f"Error al eliminar en Excel: {e}")
        
        # Recargar datos para mantener índices coherentes
        global items_cache
        reader = ExcelReader(str(EXCEL_PATH))
        reader.load(sheet_name='CONTROL GCH-GLC', skip_rows=[1])
        items_cache = reader.parse_to_items()
        
        return {"mensaje": "Ítem eliminado correctamente"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error al eliminar ítem {item_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/dashboard/stats")
async def get_dashboard_stats():
    """Obtiene estadísticas para el dashboard."""
    try:
        total_items = len(items_cache)
        
        # Contar por estado
        estados_count = {}
        for item in items_cache:
            estado = item.estado_actual or "SIN_ESTADO"
            estados_count[estado] = estados_count.get(estado, 0) + 1
        
        # Contar alertas
        vencidos = 0
        en_riesgo = 0
        en_tiempo = 0
        
        costo_total = 0
        facturados = 0
        
        for item in items_cache:
            alertas = generador_alertas.generar_alertas(item)
            tiene_critica = any(a["nivel"] == "CRITICA" or str(a["nivel"]) == "NivelAlerta.CRITICA" for a in alertas)
            tiene_alta = any(a["nivel"] == "ALTA" or str(a["nivel"]) == "NivelAlerta.ALTA" for a in alertas)
            
            if tiene_critica:
                vencidos += 1
            elif tiene_alta:
                en_riesgo += 1
            else:
                en_tiempo += 1
            
            if item.costo_total:
                costo_total += item.costo_total
            
            if item.estado_actual and "FACTURADO" in str(item.estado_actual).upper():
                facturados += 1
        
        return {
            "total_items": total_items,
            "vencidos": vencidos,
            "en_riesgo": en_riesgo,
            "en_tiempo": en_tiempo,
            "facturados": facturados,
            "costo_total": costo_total,
            "estados": estados_count
        }
    
    except Exception as e:
        logger.error(f"Error al obtener estadísticas: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/excel/upload")
async def upload_excel(file: UploadFile = File(...)):
    """
    Carga un nuevo archivo Excel.
    Reemplaza el archivo actual.
    """
    try:
        # Guardar archivo
        file_path = EXCEL_PATH
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)
        
        # Recargar datos
        global items_cache
        reader = ExcelReader(str(file_path))
        reader.load(sheet_name='CONTROL GCH-GLC', skip_rows=[1])
        items_cache = reader.parse_to_items()
        
        logger.info(f"Excel cargado: {len(items_cache)} ítems")
        
        return {
            "mensaje": "Excel cargado correctamente",
            "items": len(items_cache)
        }
    
    except Exception as e:
        logger.error(f"Error al cargar Excel: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/excel/download")
async def download_excel():
    """Descarga el archivo Excel actual."""
    if not EXCEL_PATH.exists():
        raise HTTPException(status_code=404, detail="Excel no encontrado")
    
    return FileResponse(
        path=str(EXCEL_PATH),
        filename="Control & Seguimiento de Proyectos x.xlsx",
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

