"""
Script de prueba para la funcionalidad de renombrado inteligente con IA.
Uso: python test_ia_service.py
"""

import os
import sys
import django
from pathlib import Path

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'limpiador_descargas.settings')
django.setup()

from organizador.ai_service import (
    ExtractorContenido,
    ServiceioRenombradoIA,
    obtener_servicio_ia,
    configurar_api_key
)
from organizador.models import Configuracion


def test_extractor():
    """Prueba el extractor de contenido."""
    print("\n" + "=" * 60)
    print("🧪 PRUEBA 1: Extractor de Contenido")
    print("=" * 60)
    
    # Crear archivos de prueba
    test_files = {
        'test_documento.txt': 'Este es un documento de prueba sobre Python y programación.',
        'test_seminario.txt': 'Seminario: Inteligencia Artificial en 2024. Contenido del seminario técnico.',
    }
    
    for filename, content in test_files.items():
        filepath = filename
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print(f"\n📄 Archivo: {filename}")
        print(f"   Contenido: {content[:50]}...")
        
        extracted = ExtractorContenido.extraer(filepath)
        print(f"   ✅ Extracto: {extracted[:100] if extracted else 'No extractable'}...")
        
        os.remove(filepath)


def test_ia_service():
    """Prueba el servicio de IA."""
    print("\n" + "=" * 60)
    print("🤖 PRUEBA 2: Servicio de IA")
    print("=" * 60)
    
    # Obtener API key configurada
    config = Configuracion.get_configuracion()
    
    if not config.api_key_mistral:
        print("\n⚠️  No hay API key configurada.")
        print("   Para probar la IA, configura tu API key:")
        print("   1. Ve a http://localhost:8000/configurar-ia/")
        print("   2. Ingresa tu API key de Mistral")
        print("   3. Guarda la configuración")
        return
    
    print(f"\n✅ API Key configurada: {config.api_key_mistral[:10]}...")
    
    # Inicializar servicio
    servicio = ServiceioRenombradoIA(config.api_key_mistral)
    
    if not servicio.esta_disponible():
        print("❌ Servicio de IA no disponible. Verifica que mistralai esté instalado.")
        return
    
    print("✅ Servicio de IA inicializado correctamente")
    
    # Crear archivo de prueba
    test_file = 'Seminario_Tecnologia.txt'
    content = """
    Seminario: Tendencias de Tecnología en 2024
    
    Temas cubiertos:
    - Inteligencia Artificial y Machine Learning
    - Cloud Computing
    - Seguridad Cibernética
    - DevOps y CI/CD
    
    Disertante: Dr. Juan García
    Fecha: 15 de enero de 2024
    Duración: 2 horas
    """
    
    with open(test_file, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f"\n📄 Archivo de prueba: {test_file}")
    print(f"   Contenido: Seminario sobre tendencias de tecnología")
    
    # Analizar con IA
    print("\n🤔 Analizando con IA...")
    nombre_sugerido, razon = servicio.analizar_y_renombrar(test_file)
    
    if nombre_sugerido:
        print(f"✅ Nombre sugerido: {nombre_sugerido}")
        print(f"   Razón: {razon}")
    else:
        print(f"ℹ️  {razon}")
    
    os.remove(test_file)


def test_configuracion():
    """Prueba la configuración."""
    print("\n" + "=" * 60)
    print("⚙️  PRUEBA 3: Configuración del Sistema")
    print("=" * 60)
    
    config = Configuracion.get_configuracion()
    
    print(f"\n📋 Configuración actual:")
    print(f"   Renombrado IA activo: {'✅ Sí' if config.renombrado_ia_activo else '❌ No'}")
    print(f"   API Key guardada: {'✅ Sí' if config.api_key_mistral else '❌ No'}")
    print(f"   Monitor activo: {'✅ Sí' if config.activo else '❌ No'}")
    print(f"   Mover automáticamente: {'✅ Sí' if config.mover_automaticamente else '❌ No'}")
    print(f"   Carpeta monitoreada: {config.carpeta_origen}")


def menu_principal():
    """Menú principal interactivo."""
    while True:
        print("\n" + "=" * 60)
        print("🧪 TEST SUITE - Renombrado Inteligente con IA")
        print("=" * 60)
        print("\nOpciones:")
        print("1. ✅ Probar extractor de contenido")
        print("2. 🤖 Probar servicio de IA")
        print("3. ⚙️  Ver configuración del sistema")
        print("4. 🔑 Configurar API Key")
        print("5. 🚀 Ejecutar todas las pruebas")
        print("6. 🚪 Salir")
        
        opcion = input("\nSelecciona una opción (1-6): ").strip()
        
        if opcion == '1':
            test_extractor()
        elif opcion == '2':
            test_ia_service()
        elif opcion == '3':
            test_configuracion()
        elif opcion == '4':
            api_key = input("\nIngresa tu API Key de Mistral AI: ").strip()
            if api_key:
                config = Configuracion.get_configuracion()
                config.api_key_mistral = api_key
                config.renombrado_ia_activo = True
                config.save()
                print("✅ API Key configurada correctamente")
        elif opcion == '5':
            test_extractor()
            test_configuracion()
            test_ia_service()
            print("\n✅ Todas las pruebas completadas")
        elif opcion == '6':
            print("\n👋 ¡Hasta luego!")
            break
        else:
            print("❌ Opción inválida")
        
        input("\nPresiona Enter para continuar...")


if __name__ == '__main__':
    print("\n🎯 Iniciando Test Suite de IA...")
    
    if len(sys.argv) > 1:
        cmd = sys.argv[1].lower()
        if cmd == 'test-all':
            test_extractor()
            test_configuracion()
            test_ia_service()
        elif cmd == 'test-extractor':
            test_extractor()
        elif cmd == 'test-ia':
            test_ia_service()
        elif cmd == 'test-config':
            test_configuracion()
        else:
            print(f"Comando desconocido: {cmd}")
    else:
        menu_principal()
