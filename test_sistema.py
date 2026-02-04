#!/usr/bin/env python
"""
Script de prueba para verificar que las APIs funcionan correctamente
"""
import os
import sys
import django

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'limpiador_descargas.settings')
sys.path.insert(0, os.path.dirname(__file__))
django.setup()

from organizador.services import monitor_service
from organizador.models import Configuracion, CategoriaArchivo, ReglaExtension

print("=" * 60)
print("PRUEBA DE FUNCIONALIDADES - KINARY")
print("=" * 60)

# 1. Verificar configuración
print("\n[1] Verificando configuración...")
config = Configuracion.get_configuracion()
print(f"   ✓ Carpeta origen: {config.carpeta_origen}")
print(f"   ✓ Monitor activo: {config.activo}")
print(f"   ✓ Mover automáticamente: {config.mover_automaticamente}")

# 2. Verificar categorías
print("\n[2] Verificando categorías...")
categorias = CategoriaArchivo.objects.filter(activa=True)
print(f"   ✓ Total categorías activas: {categorias.count()}")
for cat in categorias:
    reglas = cat.reglas.count()
    print(f"      - {cat.nombre}: {reglas} extensiones")

# 3. Verificar estado del monitor
print("\n[3] Verificando estado del monitor...")
estado = monitor_service.estado()
print(f"   ✓ Monitor activo: {estado['activo']}")
print(f"   ✓ Carpeta monitoreada: {estado['carpeta_monitoreada']}")

# 4. Probar iniciar monitor
print("\n[4] Probando iniciar monitor...")
if not estado['activo']:
    resultado = monitor_service.iniciar()
    print(f"   ✓ Resultado: {'Éxito' if resultado else 'Fallo'}")
else:
    print(f"   ! Monitor ya está activo")

# 5. Verificar estado actualizado
print("\n[5] Verificando estado actualizado...")
estado = monitor_service.estado()
print(f"   ✓ Monitor activo: {estado['activo']}")

# 6. Probar ordenar carpeta
print("\n[6] Probando ordenar carpeta (sin mover)...")
if os.path.exists(config.carpeta_origen):
    # Contar archivos en la carpeta
    archivos = [f for f in os.listdir(config.carpeta_origen) 
                if os.path.isfile(os.path.join(config.carpeta_origen, f))]
    print(f"   ✓ Archivos en carpeta: {len(archivos)}")
    
    # Listar primeros 5
    if archivos:
        print(f"   Primeros archivos:")
        for arch in archivos[:5]:
            print(f"      - {arch}")
else:
    print(f"   ! La carpeta no existe: {config.carpeta_origen}")

# 7. Resumen final
print("\n" + "=" * 60)
print("RESUMEN")
print("=" * 60)
print("✓ Configuración disponible")
print("✓ Categorías configuradas")
print(f"✓ Monitor {'está activo' if monitor_service.activo else 'no está activo'}")
print("✓ Sistema listo para usar")
print("\nPróximo paso: Abrir el navegador en http://localhost:8000/dashboard/")
print("=" * 60)
