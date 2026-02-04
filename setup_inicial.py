"""
Datos iniciales para el organizador de descargas.
Este script crea categorías y reglas predefinidas.

NOTA IMPORTANTE PARA DISTRIBUCIÓN:
- NO incluir db.sqlite3 en la distribución
- Las rutas se generan dinámicamente con os.path.expanduser('~')
- Si se incluye db.sqlite3, las rutas se migran automáticamente al usuario actual
"""

import os
import sys
import django

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'limpiador_descargas.settings')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
django.setup()

from organizador.models import CategoriaArchivo, ReglaExtension, Configuracion


def crear_datos_iniciales():
    """Crea las categorías y reglas iniciales."""
    
    print("🚀 Creando datos iniciales...")
    
    # Obtener la carpeta de usuario
    user_home = os.path.expanduser('~')
    
    # Definir categorías con sus carpetas destino
    categorias_data = [
        {
            'nombre': 'Imágenes',
            'icono': '🖼️',
            'carpeta_destino': os.path.join(user_home, 'Pictures'),
            'extensiones': ['jpg', 'jpeg', 'png', 'gif', 'webp', 'svg', 'bmp', 'ico', 'tiff']
        },
        {
            'nombre': 'Documentos',
            'icono': '📄',
            'carpeta_destino': os.path.join(user_home, 'Documents'),
            'extensiones': ['pdf', 'doc', 'docx', 'xls', 'xlsx', 'csv', 'ppt', 'pptx', 'txt', 'odt', 'ods', 'odp', 'rtf', 'md']
        },
        {
            'nombre': 'Instaladores',
            'icono': '💿',
            'carpeta_destino': os.path.join(user_home, 'Downloads', 'Instaladores'),
            'extensiones': ['exe', 'msi', 'dmg', 'deb', 'rpm', 'appimage', 'pkg']
        },
        {
            'nombre': 'Comprimidos',
            'icono': '📦',
            'carpeta_destino': os.path.join(user_home, 'Downloads', 'Comprimidos'),
            'extensiones': ['zip', 'rar', '7z', 'tar', 'gz', 'bz2', 'xz']
        },
        {
            'nombre': 'Música',
            'icono': '🎵',
            'carpeta_destino': os.path.join(user_home, 'Music'),
            'extensiones': ['mp3', 'wav', 'flac', 'aac', 'ogg', 'wma', 'm4a']
        },
        {
            'nombre': 'Videos',
            'icono': '🎬',
            'carpeta_destino': os.path.join(user_home, 'Videos'),
            'extensiones': ['mp4', 'mkv', 'avi', 'mov', 'wmv', 'webm', 'flv', 'm4v']
        },
        {
            'nombre': 'Código',
            'icono': '💻',
            'carpeta_destino': os.path.join(user_home, 'Downloads', 'Codigo'),
            'extensiones': ['py', 'js', 'html', 'css', 'java', 'cpp', 'c', 'h', 'json', 'xml', 'yaml', 'yml']
        },
        {
            'nombre': 'Mermaids',
            'icono': '🐟',
            'carpeta_destino': os.path.join(user_home, 'Downloads', 'Mermaids'),
            'extensiones': ['mmd', 'mermaid']
        },
        {
            'nombre': 'Logs',
            'icono': '📋',
            'carpeta_destino': os.path.join(user_home, 'Downloads', 'Log'),
            'extensiones': ['log']
        },
    ]
    
    for cat_data in categorias_data:
        categoria, created = CategoriaArchivo.objects.get_or_create(
            nombre=cat_data['nombre'],
            defaults={
                'icono': cat_data['icono'],
                'carpeta_destino': cat_data['carpeta_destino'],
            }
        )
        
        if created:
            print(f"  ✅ Categoría creada: {categoria}")
        else:
            print(f"  ⏭️ Categoría ya existe: {categoria}")
        
        # Crear reglas para cada extensión
        for ext in cat_data['extensiones']:
            regla, regla_created = ReglaExtension.objects.get_or_create(
                extension=ext,
                defaults={'categoria': categoria}
            )
            if regla_created:
                print(f"    + Regla: .{ext}")
    
    # Crear configuración inicial
    config = Configuracion.get_configuracion()
    print(f"\n📁 Carpeta monitoreada: {config.carpeta_origen}")
    
    print("\n✨ ¡Datos iniciales creados exitosamente!")
    print("\nPara iniciar el servidor web:")
    print("  python manage.py runserver")
    print("\nPara iniciar el monitor de descargas:")
    print("  python manage.py monitor")


if __name__ == '__main__':
    crear_datos_iniciales()
