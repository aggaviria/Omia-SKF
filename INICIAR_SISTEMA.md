# Cómo Iniciar el Sistema Completo

## Paso 1: Iniciar el Backend

Abre una terminal en el directorio del proyecto y ejecuta:

```bash
cd backend
python main.py
```

O usando uvicorn directamente:

```bash
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

El servidor estará disponible en: `http://localhost:8000`

### Verificar que funciona

1. Abre en el navegador: `http://localhost:8000/docs`
   - Deberías ver la documentación interactiva de la API (Swagger UI)

2. Prueba el endpoint raíz: `http://localhost:8000/`
   - Deberías ver un JSON con información del sistema

3. Prueba las estadísticas: `http://localhost:8000/api/dashboard/stats`
   - Deberías ver estadísticas de los proyectos

## Paso 2: Abrir el Frontend

### Opción A: Servidor HTTP simple

Abre otra terminal y ejecuta:

```bash
cd frontend
python -m http.server 8080
```

Luego abre en el navegador: `http://localhost:8080`

### Opción B: Abrir directamente

Abre el archivo `frontend/index.html` directamente en el navegador.

**Nota:** Algunas funcionalidades pueden requerir un servidor HTTP debido a CORS.

### Opción C: Servir desde FastAPI

El backend ya está configurado para servir archivos estáticos desde `/static`

Abre: `http://localhost:8000/static/index.html`

## Verificación Completa

1. ✅ Backend corriendo en puerto 8000
2. ✅ Frontend accesible
3. ✅ Dashboard muestra estadísticas
4. ✅ Tabla muestra proyectos del Excel
5. ✅ Filtros funcionan
6. ✅ Click en proyecto muestra detalle

## Solución de Problemas

### Error: "Address already in use"
- El puerto 8000 está ocupado
- Cambia el puerto en `main.py` o cierra el proceso que lo usa

### Error: "CORS" en el navegador
- Asegúrate de que el backend esté corriendo
- Verifica que la URL de la API en `frontend/js/api.js` sea correcta

### No se cargan los datos
- Verifica que el Excel esté en `data/Control & Seguimiento de Proyectos x.xlsx`
- Revisa la consola del navegador (F12) para ver errores
- Verifica que el backend esté corriendo

### El frontend no se conecta al backend
- Verifica que la URL en `frontend/js/api.js` sea `http://localhost:8000/api`
- Asegúrate de que el backend esté corriendo
- Revisa la consola del navegador para errores de conexión

