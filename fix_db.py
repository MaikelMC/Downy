#!/usr/bin/env python
"""Script para reparar base de datos - Agregar columnas faltantes"""
import sqlite3
import os

# Obtener ruta de la BD
db_file = 'db.sqlite3'

if not os.path.exists(db_file):
    print(f"❌ Base de datos no encontrada: {db_file}")
    exit(1)

print(f"📂 Conectando a: {db_file}")

conn = sqlite3.connect(db_file)
cursor = conn.cursor()

try:
    print("\n🔧 Reparando columnas faltantes...")
    
    # Tabla organizador_configuracion
    print("\n1️⃣  Tabla: organizador_configuracion")
    cursor.execute("PRAGMA table_info(organizador_configuracion);")
    cols = {row[1] for row in cursor.fetchall()}
    
    campos_necesarios = {
        'renombrado_ia_activo': 'ALTER TABLE organizador_configuracion ADD COLUMN renombrado_ia_activo BOOLEAN DEFAULT 0',
        'api_key_mistral': 'ALTER TABLE organizador_configuracion ADD COLUMN api_key_mistral VARCHAR(500)',
    }
    
    for campo, sql in campos_necesarios.items():
        if campo not in cols:
            print(f"   ➕ Agregando {campo}...")
            cursor.execute(sql)
            print(f"      ✅ Agregado")
        else:
            print(f"   ✓ {campo} ya existe")
    
    # Tabla organizador_historialmovimiento
    print("\n2️⃣  Tabla: organizador_historialmovimiento")
    cursor.execute("PRAGMA table_info(organizador_historialmovimiento);")
    cols = {row[1] for row in cursor.fetchall()}
    
    campos_necesarios = {
        'renombrado_por_ia': 'ALTER TABLE organizador_historialmovimiento ADD COLUMN renombrado_por_ia BOOLEAN DEFAULT 0',
        'nombre_original': 'ALTER TABLE organizador_historialmovimiento ADD COLUMN nombre_original VARCHAR(255)',
        'razon_renombrado': 'ALTER TABLE organizador_historialmovimiento ADD COLUMN razon_renombrado TEXT',
    }
    
    for campo, sql in campos_necesarios.items():
        if campo not in cols:
            print(f"   ➕ Agregando {campo}...")
            cursor.execute(sql)
            print(f"      ✅ Agregado")
        else:
            print(f"   ✓ {campo} ya existe")
    
    conn.commit()
    print("\n✅ Base de datos reparada exitosamente")
    
except sqlite3.OperationalError as e:
    print(f"\n❌ Error SQL: {e}")
    conn.rollback()
    exit(1)
except Exception as e:
    print(f"\n❌ Error: {e}")
    conn.rollback()
    exit(1)
finally:
    conn.close()
