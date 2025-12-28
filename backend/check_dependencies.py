"""
Script rápido para verificar si las dependencias están instaladas.
"""

import sys
import io

# Configurar encoding para Windows
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

dependencies = {
    'fastapi': 'FastAPI',
    'uvicorn': 'Uvicorn',
    'pandas': 'Pandas',
    'openpyxl': 'OpenPyXL',
    'pydantic': 'Pydantic',
    'python_multipart': 'python-multipart',
    'dateutil': 'python-dateutil'
}

print("Verificando dependencias...")
print("=" * 50)

missing = []
installed = []

for module, name in dependencies.items():
    try:
        __import__(module)
        print(f"[OK] {name:20s} - Instalado")
        installed.append(name)
    except ImportError:
        print(f"[NO] {name:20s} - NO instalado")
        missing.append(name)

print("=" * 50)
print(f"\nInstaladas: {len(installed)}/{len(dependencies)}")
print(f"Faltantes: {len(missing)}/{len(dependencies)}")

if missing:
    print("\nDependencias faltantes:")
    for dep in missing:
        print(f"   - {dep}")
    print("\nPara instalar, ejecuta:")
    print("pip install fastapi uvicorn pandas openpyxl pydantic python-multipart python-dateutil")
    sys.exit(1)
else:
    print("\nTodas las dependencias estan instaladas!")
    sys.exit(0)

