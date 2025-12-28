# Cómo Activar el Entorno Virtual

## Opción 1: PowerShell (Recomendado)

Abre PowerShell en el directorio del proyecto y ejecuta:

```powershell
.\venv\Scripts\Activate.ps1
```

Si obtienes un error de política de ejecución, ejecuta primero:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

Luego intenta activar de nuevo.

## Opción 2: Command Prompt (CMD)

Abre CMD en el directorio del proyecto y ejecuta:

```cmd
venv\Scripts\activate.bat
```

## Opción 3: Crear un Nuevo Entorno Virtual

Si el entorno virtual está corrupto, elimínalo y crea uno nuevo:

```powershell
# Eliminar el entorno virtual existente (si es necesario)
Remove-Item -Recurse -Force venv

# Crear nuevo entorno virtual
python -m venv venv

# Activar
.\venv\Scripts\Activate.ps1
```

## Verificar que está Activado

Cuando el entorno virtual esté activado, verás `(venv)` al inicio de tu prompt:

```
(venv) PS C:\Users\alvaro\Omia-SKF>
```

## Instalar Dependencias

Una vez activado, instala las dependencias:

```powershell
pip install fastapi==0.104.1 "uvicorn[standard]==0.24.0" pandas==2.1.3 openpyxl==3.1.2 pydantic==2.5.0 python-multipart==0.0.6 python-dateutil==2.8.2
```

O desde el archivo requirements.txt:

```powershell
cd backend
pip install -r requirements.txt
```

