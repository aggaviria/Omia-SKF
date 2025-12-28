# Instalación Manual de Dependencias

## Dependencias Requeridas

Para que el sistema funcione correctamente, necesitas instalar las siguientes dependencias de Python:

### Lista Completa de Dependencias

```
fastapi==0.104.1
uvicorn[standard]==0.24.0
pandas==2.1.3
openpyxl==3.1.2
pydantic==2.5.0
python-multipart==0.0.6
python-dateutil==2.8.2
```

## Instalación Manual

### Opción 1: Instalar una por una

Abre tu terminal/PowerShell y ejecuta cada comando:

```bash
pip install fastapi==0.104.1
pip install "uvicorn[standard]==0.24.0"
pip install pandas==2.1.3
pip install openpyxl==3.1.2
pip install pydantic==2.5.0
pip install python-multipart==0.0.6
pip install python-dateutil==2.8.2
```

### Opción 2: Instalar todas de una vez

```bash
pip install fastapi==0.104.1 "uvicorn[standard]==0.24.0" pandas==2.1.3 openpyxl==3.1.2 pydantic==2.5.0 python-multipart==0.0.6 python-dateutil==2.8.2
```

### Opción 3: Desde el archivo requirements.txt

Si el archivo `backend/requirements.txt` existe, puedes usar:

```bash
cd backend
pip install -r requirements.txt
```

## Verificación

Para verificar que todas las dependencias están instaladas, ejecuta:

```bash
python -c "import fastapi, uvicorn, pandas, openpyxl, pydantic; print('✅ Todas las dependencias están instaladas')"
```

## Descripción de cada dependencia

- **fastapi**: Framework web para crear la API REST
- **uvicorn**: Servidor ASGI para ejecutar FastAPI
- **pandas**: Librería para manipulación de datos (lectura de Excel)
- **openpyxl**: Librería para leer/escribir archivos Excel (.xlsx)
- **pydantic**: Validación de datos y modelos
- **python-multipart**: Soporte para formularios multipart (carga de archivos)
- **python-dateutil**: Utilidades para manejo de fechas

## Notas

- Asegúrate de estar usando Python 3.9 o superior
- Si tienes problemas con permisos, usa `pip install --user` o ejecuta como administrador
- Si usas un entorno virtual, actívalo antes de instalar

