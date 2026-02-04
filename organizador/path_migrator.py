"""
Servicio de migración de rutas de usuario.
Detecta y convierte rutas de otros usuarios a rutas del usuario actual.

Optimizado para rendimiento con caché de patrones compilados.
"""

import os
import re
import logging

logger = logging.getLogger(__name__)


class PathMigrator:
    """
    Servicio para migrar rutas de usuario de una instalación a otra.
    
    Este servicio detecta rutas que pertenecen a otros usuarios de Windows/Mac/Linux
    y las convierte automáticamente a las rutas equivalentes del usuario actual.
    
    Optimizaciones:
    - Patrones regex precompilados
    - Caché de rutas verificadas
    """
    
    # Patrones precompilados para mejor rendimiento
    _PATRON_WINDOWS = re.compile(r'^[A-Za-z]:[/\\]Users[/\\]([^/\\]+)[/\\](.*)$', re.IGNORECASE)
    _PATRON_UNIX = re.compile(r'^/(?:home|Users)/([^/]+)/(.*)$')
    _PATRON_TILDE = re.compile(r'^~[/\\](.*)$')
    _PATRON_USERS = re.compile(r'[/\\]Users[/\\]|[/\\]home[/\\]', re.IGNORECASE)
    
    # Carpetas especiales que se deben mapear (frozenset para búsquedas O(1))
    CARPETAS_ESPECIALES = {
        'Downloads': 'Downloads',
        'Descargas': 'Downloads',
        'Documents': 'Documents',
        'Documentos': 'Documents', 
        'Pictures': 'Pictures',
        'Imágenes': 'Pictures',
        'Imagenes': 'Pictures',
        'Music': 'Music',
        'Música': 'Music',
        'Musica': 'Music',
        'Videos': 'Videos',
        'Vídeos': 'Videos',
        'Desktop': 'Desktop',
        'Escritorio': 'Desktop',
    }
    
    def __init__(self):
        """Inicializa el migrador con la información del usuario actual."""
        self.user_home = os.path.expanduser('~')
        self.current_username = os.path.basename(self.user_home)
        
        # Detectar el sistema operativo
        if os.name == 'nt':
            # Windows
            self.os_type = 'windows'
            self.users_base = os.path.dirname(self.user_home)  # C:\Users
        else:
            # macOS o Linux
            self.os_type = 'unix'
            if self.user_home.startswith('/Users'):
                self.users_base = '/Users'  # macOS
            else:
                self.users_base = '/home'  # Linux
    
    def necesita_migracion(self, ruta):
        """
        Determina si una ruta necesita ser migrada al usuario actual.
        Optimizado con patrones precompilados.
        """
        if not ruta:
            return False
        
        ruta_normalizada = os.path.normpath(ruta)
        
        # Verificar si la ruta ya es válida para el usuario actual
        if ruta_normalizada.startswith(self.user_home):
            if os.path.exists(ruta_normalizada):
                return False
        
        # Verificar con patrón Windows
        match = self._PATRON_WINDOWS.match(ruta_normalizada)
        if match:
            usuario_en_ruta = match.group(1)
            if usuario_en_ruta.lower() != self.current_username.lower():
                return True
        
        # Verificar con patrón Unix
        match = self._PATRON_UNIX.match(ruta_normalizada)
        if match:
            usuario_en_ruta = match.group(1)
            if usuario_en_ruta != self.current_username:
                return True
        
        # Si la ruta no existe y contiene "Users" o "home", necesita migración
        if not os.path.exists(ruta_normalizada):
            if self._PATRON_USERS.search(ruta_normalizada):
                return True
        
        return False
    
    def migrar_ruta(self, ruta_original):
        """
        Migra una ruta de otro usuario a la ruta equivalente del usuario actual.
        Optimizado con patrones precompilados.
        """
        if not ruta_original:
            return os.path.join(self.user_home, 'Downloads')
        
        ruta_normalizada = os.path.normpath(ruta_original)
        ruta_relativa = None
        
        # Intentar con patrón Windows
        match = self._PATRON_WINDOWS.match(ruta_normalizada)
        if match:
            ruta_relativa = match.group(2)
        
        # Intentar con patrón Unix
        if not ruta_relativa:
            match = self._PATRON_UNIX.match(ruta_normalizada)
            if match:
                ruta_relativa = match.group(2)
        
        # Intentar con patrón tilde
        if not ruta_relativa:
            match = self._PATRON_TILDE.match(ruta_normalizada)
            if match:
                ruta_relativa = match.group(1)
        
        if ruta_relativa:
            # Mapear carpetas especiales si es necesario
            partes = ruta_relativa.replace('\\', '/').split('/')
            if partes and partes[0] in self.CARPETAS_ESPECIALES:
                partes[0] = self.CARPETAS_ESPECIALES[partes[0]]
                return os.path.normpath(os.path.join(self.user_home, *partes))
            return os.path.normpath(os.path.join(self.user_home, ruta_relativa))
        
        # Fallback a Downloads
        logger.warning(f"No se pudo migrar la ruta: {ruta_original}")
        return os.path.join(self.user_home, 'Downloads')
    
    def obtener_ruta_usuario_actual(self, carpeta_relativa):
        """
        Obtiene una ruta absoluta para una carpeta relativa al home del usuario.
        
        Args:
            carpeta_relativa: Ruta relativa al home (ej: 'Downloads/Instaladores')
            
        Returns:
            Ruta absoluta en el sistema del usuario actual
        """
        return os.path.join(self.user_home, carpeta_relativa)
    
    def crear_carpeta_si_no_existe(self, ruta):
        """
        Crea una carpeta si no existe.
        
        Args:
            ruta: La ruta de la carpeta a crear
            
        Returns:
            True si la carpeta existe o fue creada, False en caso de error
        """
        try:
            if not os.path.exists(ruta):
                os.makedirs(ruta, exist_ok=True)
                logger.info(f"Carpeta creada: {ruta}")
            return True
        except Exception as e:
            logger.error(f"Error al crear carpeta {ruta}: {e}")
            return False


def verificar_y_migrar_configuracion():
    """
    Función de utilidad para verificar y migrar toda la configuración.
    Puede ser llamada manualmente o desde el setup inicial.
    """
    from organizador.models import Configuracion, CategoriaArchivo
    
    migrator = PathMigrator()
    cambios = 0
    
    print("\n🔍 Verificando configuración de rutas...")
    
    # Verificar configuración principal
    try:
        config = Configuracion.get_configuracion()
        if migrator.necesita_migracion(config.carpeta_origen):
            ruta_anterior = config.carpeta_origen
            config.carpeta_origen = migrator.migrar_ruta(config.carpeta_origen)
            config.save()
            print(f"  ✅ Carpeta de origen actualizada:")
            print(f"     Antes: {ruta_anterior}")
            print(f"     Ahora: {config.carpeta_origen}")
            cambios += 1
        else:
            print(f"  ✓ Carpeta de origen OK: {config.carpeta_origen}")
    except Exception as e:
        print(f"  ⚠ Error al verificar configuración: {e}")
    
    # Verificar categorías
    print("\n📁 Verificando categorías...")
    for categoria in CategoriaArchivo.objects.all():
        if migrator.necesita_migracion(categoria.carpeta_destino):
            ruta_anterior = categoria.carpeta_destino
            categoria.carpeta_destino = migrator.migrar_ruta(categoria.carpeta_destino)
            categoria.save()
            print(f"  ✅ {categoria.icono} {categoria.nombre}:")
            print(f"     Antes: {ruta_anterior}")
            print(f"     Ahora: {categoria.carpeta_destino}")
            cambios += 1
        else:
            print(f"  ✓ {categoria.icono} {categoria.nombre}: OK")
    
    if cambios > 0:
        print(f"\n✨ Se actualizaron {cambios} ruta(s) al usuario actual.")
    else:
        print("\n✓ Todas las rutas están correctamente configuradas.")
    
    return cambios
