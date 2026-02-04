# run_desktop.py
# Script principal para ejecutar la aplicación como escritorio con pywebview
# Optimizado para inicio rápido y bajo consumo de recursos

import os
import sys
import threading
import time
import socket

# Configurar codificación UTF-8 para soportar emojis en Windows
if sys.stdout is not None and hasattr(sys.stdout, 'reconfigure'):
    try:
        if sys.stdout.encoding != 'utf-8':
            sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass

# Configurar rutas ANTES de importar Django
if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

sys.path.insert(0, BASE_DIR)
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'limpiador_descargas.settings')

# Constantes
PUERTO_BASE = 8765
MAX_PUERTOS = 50  # Reducido para búsqueda más rápida


def puerto_disponible(puerto):
    """Verifica si un puerto está disponible de forma eficiente."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.1)  # Timeout corto para rapidez
            s.bind(('127.0.0.1', puerto))
            return True
    except OSError:
        return False


def encontrar_puerto_libre(inicio=PUERTO_BASE):
    """Encuentra un puerto libre de forma optimizada."""
    for puerto in range(inicio, inicio + MAX_PUERTOS):
        if puerto_disponible(puerto):
            return puerto
    return inicio

def run_django(puerto):
    """Ejecuta el servidor Django en un hilo separado (optimizado)."""
    from django.core.management import execute_from_command_line
    import django
    
    # Inicializar Django una sola vez
    django.setup()
    
    # Ejecutar migraciones (silenciosas si no hay cambios)
    try:
        execute_from_command_line(['manage.py', 'migrate', '--run-syncdb', '--verbosity=0'])
    except Exception as e:
        print(f"[!] Migración: {e}")
    
    # Verificar si es primera ejecución y crear datos iniciales
    try:
        from organizador.models import CategoriaArchivo
        if CategoriaArchivo.objects.count() == 0:
            print("[*] Primera ejecución - Creando categorías iniciales...")
            crear_datos_iniciales_app()
            print("[OK] Categorías creadas correctamente.")
    except Exception as e:
        print(f"[!] Error creando categorías: {e}")
    
    # Verificar y migrar rutas solo si es necesario
    try:
        from organizador.path_migrator import PathMigrator, verificar_y_migrar_configuracion
        from organizador.models import Configuracion
        
        migrator = PathMigrator()
        config = Configuracion.get_configuracion()
        
        # Solo ejecutar migración completa si la ruta principal necesita migración
        if migrator.necesita_migracion(config.carpeta_origen):
            print("[*] Migrando rutas al usuario actual...")
            verificar_y_migrar_configuracion()
    except Exception as e:
        print(f"[!] Rutas: {e}")
    
    # Iniciar servidor Django (sin reloader para mejor rendimiento)
    execute_from_command_line([
        'manage.py', 'runserver', 
        f'127.0.0.1:{puerto}', 
        '--noreload'
    ])


def crear_datos_iniciales_app():
    """Crea las categorías y reglas iniciales para el usuario actual."""
    import os
    from organizador.models import CategoriaArchivo, ReglaExtension, Configuracion
    
    user_home = os.path.expanduser('~')
    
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
            print(f"  + Categoría: {categoria}")
        
        # Siempre verificar/crear las extensiones para esta categoría
        for ext in cat_data['extensiones']:
            ReglaExtension.objects.get_or_create(
                extension=ext.lower(),
                defaults={'categoria': categoria}
            )
    
    # Crear configuración inicial con la carpeta de Downloads del usuario actual
    config = Configuracion.get_configuracion()
    config.carpeta_origen = os.path.join(user_home, 'Downloads')
    config.save()
    
    print("[OK] Datos iniciales creados correctamente.")


def esperar_servidor(puerto, timeout=15):
    """Espera a que el servidor Django esté listo de forma inteligente."""
    import urllib.request
    import urllib.error
    import http.client
    
    url = f'http://127.0.0.1:{puerto}/'
    inicio = time.time()
    
    while time.time() - inicio < timeout:
        try:
            urllib.request.urlopen(url, timeout=2)
            return True
        except (urllib.error.URLError, ConnectionRefusedError, 
                http.client.RemoteDisconnected, ConnectionResetError,
                OSError):
            time.sleep(0.5)  # Esperar un poco más entre intentos
    return False


def main():
    """Función principal optimizada para inicio rápido."""
    import webview
    
    # Encontrar puerto disponible
    puerto = encontrar_puerto_libre(PUERTO_BASE)
    print(f"[*] Iniciando servidor en puerto {puerto}...")
    
    # Iniciar Django en hilo separado (daemon para cierre limpio)
    django_thread = threading.Thread(target=run_django, args=(puerto,), daemon=True)
    django_thread.start()
    
    # Esperar a que el servidor esté listo (inteligente, no espera fija)
    print("[*] Esperando servidor...")
    if not esperar_servidor(puerto, timeout=20):
        print("[!] Timeout esperando servidor, continuando de todos modos...")
    
    # Crear ventana de la aplicación
    print("[*] Abriendo aplicación...")
    window = webview.create_window(
        'Kinary - Limpiador Inteligente de Descargas',
        f'http://127.0.0.1:{puerto}',
        width=1280,
        height=800,
        resizable=True,
        min_size=(900, 600),
        confirm_close=True,
        text_select=True
    )
    
    # Iniciar la GUI (bloqueante)
    webview.start(debug=False)
    
    print("[OK] Aplicación cerrada.")


if __name__ == '__main__':
    main()
