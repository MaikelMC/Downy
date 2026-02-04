"""
Migración manual: Agregar columnas de soporte para IA a tabla existente
Este script se ejecuta directamente sin dependencias externas
"""

import os
import sys
import django
import sqlite3
from pathlib import Path

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'limpiador_descargas.settings')
sys.path.insert(0, str(Path(__file__).parent))

# Obtener ruta de la BD
from django.conf import settings
db_path = settings.DATABASES['default']['NAME']

print(f"📂 Base de datos: {db_path}")

# Conectar a SQLite
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

try:
    # Verificar que las tablas existan
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = [row[0] for row in cursor.fetchall()]
    print(f"📋 Tablas encontradas: {tables}")
    
    # Agregar columnas a organizador_configuracion si no existen
    print("\n🔧 Verificando columnas en organizador_configuracion...")
    
    cursor.execute("PRAGMA table_info(organizador_configuracion);")
    columns = {row[1] for row in cursor.fetchall()}
    print(f"   Columnas actuales: {columns}")
    
    # Agregar renombrado_ia_activo
    if 'renombrado_ia_activo' not in columns:
        print("   ➕ Agregando renombrado_ia_activo...")
        cursor.execute("""
            ALTER TABLE organizador_configuracion 
            ADD COLUMN renombrado_ia_activo BOOLEAN DEFAULT 0
        """)
        print("      ✅ Agregado")
    else:
        print("      ✓ Ya existe")
    
    # Agregar api_key_mistral
    if 'api_key_mistral' not in columns:
        print("   ➕ Agregando api_key_mistral...")
        cursor.execute("""
            ALTER TABLE organizador_configuracion 
            ADD COLUMN api_key_mistral VARCHAR(500) NULL
        """)
        print("      ✅ Agregado")
    else:
        print("      ✓ Ya existe")
    
    # Verificar columnas en organizador_historialmovimiento
    print("\n🔧 Verificando columnas en organizador_historialmovimiento...")
    
    cursor.execute("PRAGMA table_info(organizador_historialmovimiento);")
    columns = {row[1] for row in cursor.fetchall()}
    print(f"   Columnas actuales: {columns}")
    
    # Agregar renombrado_por_ia
    if 'renombrado_por_ia' not in columns:
        print("   ➕ Agregando renombrado_por_ia...")
        cursor.execute("""
            ALTER TABLE organizador_historialmovimiento 
            ADD COLUMN renombrado_por_ia BOOLEAN DEFAULT 0
        """)
        print("      ✅ Agregado")
    else:
        print("      ✓ Ya existe")
    
    # Agregar nombre_original
    if 'nombre_original' not in columns:
        print("   ➕ Agregando nombre_original...")
        cursor.execute("""
            ALTER TABLE organizador_historialmovimiento 
            ADD COLUMN nombre_original VARCHAR(255) NULL
        """)
        print("      ✅ Agregado")
    else:
        print("      ✓ Ya existe")
    
    # Agregar razon_renombrado
    if 'razon_renombrado' not in columns:
        print("   ➕ Agregando razon_renombrado...")
        cursor.execute("""
            ALTER TABLE organizador_historialmovimiento 
            ADD COLUMN razon_renombrado TEXT NULL
        """)
        print("      ✅ Agregado")
    else:
        print("      ✓ Ya existe")
    
    # Confirmar cambios
    conn.commit()
    print("\n✅ Todas las columnas se agregaron correctamente")
    
except sqlite3.OperationalError as e:
    print(f"\n❌ Error: {e}")
    conn.rollback()
except Exception as e:
    print(f"\n❌ Error inesperado: {e}")
    conn.rollback()
finally:
    conn.close()
