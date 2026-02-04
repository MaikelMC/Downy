"""
Servicio de monitoreo de carpeta de descargas usando watchdog.
Este módulo contiene la lógica para observar cambios en la carpeta
y mover archivos automáticamente según las reglas configuradas.

Optimizaciones:
- Caché de reglas para reducir consultas a la base de datos
- Thread-safe con locks apropiados
- Manejo eficiente de memoria con sets en lugar de listas
"""

import os
import shutil
import time
import threading
import logging

# Configurar logging solo si no está configurado
logger = logging.getLogger(__name__)
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

# Importar watchdog con manejo de errores
try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
    WATCHDOG_AVAILABLE = True
except ImportError as e:
    WATCHDOG_AVAILABLE = False
    logger.warning(f"watchdog no instalado: {e}")

# Importar servicio de IA
try:
    from .ai_service import obtener_servicio_ia
    IA_DISPONIBLE = True
except (ImportError, ModuleNotFoundError):
    IA_DISPONIBLE = False
    logger.warning("Módulo de IA no disponible")


class OrganizadorHandler(FileSystemEventHandler if WATCHDOG_AVAILABLE else object):
    """Manejador de eventos del sistema de archivos optimizado."""
    
    # Extensiones temporales a ignorar
    EXTENSIONES_TEMP = frozenset({'.tmp', '.crdownload', '.part', '.download', '.partial'})
    
    # Extensiones que soportan renombrado por IA
    EXTENSIONES_SOPORTADAS_IA = frozenset({'.docx', '.pdf', '.txt', '.md'})

    def __init__(self, reglas_callback, historial_callback, config_callback=None):
        """
        Args:
            reglas_callback: Función que retorna las reglas activas
            historial_callback: Función para registrar movimientos en el historial
            config_callback: Función para obtener la configuración (incluyendo estado de IA)
        """
        if WATCHDOG_AVAILABLE:
            super().__init__()
        self.reglas_callback = reglas_callback
        self.historial_callback = historial_callback
        self.config_callback = config_callback
        self._procesando = set()  # Evitar procesar el mismo archivo múltiples veces
        self._lock = threading.Lock()  # Lock para thread-safety
        self._timers = {}  # Almacenar timers para poder cancelarlos

    def on_created(self, event):
        """Se ejecuta cuando se crea un nuevo archivo."""
        if event.is_directory:
            return
        
        # Ignorar archivos temporales inmediatamente
        if any(event.src_path.lower().endswith(ext) for ext in self.EXTENSIONES_TEMP):
            return
        
        # Espera para asegurar que el archivo se ha completado
        self._programar_procesamiento(event.src_path, delay=2.0)

    def on_moved(self, event):
        """Se ejecuta cuando se mueve/renombra un archivo (común en descargas)."""
        if event.is_directory:
            return
        
        # Ignorar si el destino es temporal
        if any(event.dest_path.lower().endswith(ext) for ext in self.EXTENSIONES_TEMP):
            return
        
        self._programar_procesamiento(event.dest_path, delay=1.0)
    
    def _programar_procesamiento(self, ruta, delay):
        """Programa el procesamiento de un archivo con debounce."""
        with self._lock:
            # Cancelar timer anterior si existe (debounce)
            if ruta in self._timers:
                self._timers[ruta].cancel()
            
            timer = threading.Timer(delay, self._procesar_archivo, args=[ruta])
            self._timers[ruta] = timer
            timer.start()

    def _procesar_archivo(self, ruta_archivo):
        """Procesa un archivo y lo mueve según las reglas."""
        # Evitar procesar el mismo archivo múltiples veces
        if ruta_archivo in self._procesando:
            return
        
        self._procesando.add(ruta_archivo)
        
        try:
            # Verificar que el archivo existe y no es temporal
            if not os.path.exists(ruta_archivo):
                logger.warning(f"Archivo no existe: {ruta_archivo}")
                return
            
            nombre_archivo = os.path.basename(ruta_archivo)
            logger.info(f"📂 Procesando archivo: {nombre_archivo}")
            
            # Ignorar archivos temporales
            if nombre_archivo.startswith('.') or nombre_archivo.endswith(('.tmp', '.crdownload', '.part')):
                logger.info(f"⏭️ Ignorando archivo temporal: {nombre_archivo}")
                return
            
            # Obtener extensión
            _, extension = os.path.splitext(nombre_archivo)
            extension = extension.lower().lstrip('.')
            
            if not extension:
                logger.info(f"⏭️ Archivo sin extensión: {nombre_archivo}")
                return
            
            logger.info(f"🔍 Buscando regla para extensión: .{extension}")
            
            # Obtener reglas y buscar coincidencia
            reglas = self.reglas_callback()
            logger.info(f"📋 Reglas cargadas: {len(reglas)}")
            
            regla_encontrada = False
            for regla in reglas:
                if regla['extension'] == extension:
                    logger.info(f"✅ Regla encontrada: .{extension} → {regla['categoria_nombre']}")
                    self._mover_archivo(ruta_archivo, regla)
                    regla_encontrada = True
                    break
            
            if not regla_encontrada:
                logger.info(f"⚠️ No hay regla para extensión .{extension}")
        
        except Exception as e:
            logger.error(f"Error procesando archivo {ruta_archivo}: {e}")
            import traceback
            logger.error(traceback.format_exc())
        
        finally:
            self._procesando.discard(ruta_archivo)

    def _mover_archivo(self, ruta_origen, regla):
        """Mueve un archivo a la carpeta de destino según la regla."""
        try:
            nombre_archivo = os.path.basename(ruta_origen)
            nombre_sin_ext, extension = os.path.splitext(nombre_archivo)
            carpeta_destino = regla['carpeta_destino']
            
            # Intentar renombrado por IA si está configurado
            nombre_renombrado = nombre_archivo
            nombre_original = None
            razon_renombrado = None
            renombrado_por_ia = False
            
            if IA_DISPONIBLE and self.config_callback:
                try:
                    config = self.config_callback()
                    if config.get('renombrado_ia_activo') and extension.lower() in self.EXTENSIONES_SOPORTADAS_IA:
                        logger.info(f"🤖 Analizando con IA: {nombre_archivo}")
                        
                        servicio_ia = obtener_servicio_ia(config.get('api_key_mistral'))
                        
                        if servicio_ia.esta_disponible():
                            nombre_sugerido, razon = servicio_ia.analizar_y_renombrar(ruta_origen)
                            
                            if nombre_sugerido and nombre_sugerido != nombre_archivo:
                                nombre_renombrado = nombre_sugerido
                                nombre_original = nombre_archivo
                                razon_renombrado = razon
                                renombrado_por_ia = True
                                logger.info(f"✨ Renombrado por IA: {nombre_archivo} → {nombre_renombrado}")
                            else:
                                logger.info(f"ℹ️ Nombre actual es apropiado: {nombre_archivo}")
                        else:
                            logger.warning("Servicio de IA no disponible")
                except Exception as e:
                    logger.warning(f"⚠️ Error analizando con IA: {e}")
                    # Continuar sin renombrado por IA
            
            # Crear carpeta destino si no existe
            os.makedirs(carpeta_destino, exist_ok=True)
            
            ruta_destino = os.path.join(carpeta_destino, nombre_renombrado)
            
            # Manejar archivos duplicados
            ruta_destino = self._obtener_ruta_unica(ruta_destino)
            
            # Mover archivo
            shutil.move(ruta_origen, ruta_destino)
            
            logger.info(f"✅ Movido: {nombre_archivo} → {carpeta_destino}")
            
            # Registrar en historial
            self.historial_callback(
                nombre_archivo=os.path.basename(ruta_destino),
                nombre_original=nombre_original,
                extension=regla['extension'],
                ruta_origen=ruta_origen,
                ruta_destino=ruta_destino,
                categoria_id=regla.get('categoria_id'),
                exitoso=True,
                renombrado_por_ia=renombrado_por_ia,
                razon_renombrado=razon_renombrado
            )
            
        except Exception as e:
            logger.error(f"❌ Error moviendo {ruta_origen}: {e}")
            
            self.historial_callback(
                nombre_archivo=os.path.basename(ruta_origen),
                extension=regla['extension'],
                ruta_origen=ruta_origen,
                ruta_destino=regla['carpeta_destino'],
                categoria_id=regla.get('categoria_id'),
                exitoso=False,
                mensaje_error=str(e)
            )

    def _obtener_ruta_unica(self, ruta):
        """Genera una ruta única si el archivo ya existe."""
        if not os.path.exists(ruta):
            return ruta
        
        base, extension = os.path.splitext(ruta)
        contador = 1
        
        while os.path.exists(f"{base}({contador}){extension}"):
            contador += 1
        
        return f"{base}({contador}){extension}"


class MonitorDescargasService:
    """Servicio singleton para monitorear la carpeta de descargas.
    
    Optimizaciones:
    - Caché de reglas con TTL para reducir consultas a la base de datos
    - Thread-safe con locks apropiados
    - Conexión de base de datos optimizada para threads
    """
    
    _instance = None
    _lock = threading.Lock()
    
    # Caché de reglas
    CACHE_TTL = 30  # Segundos antes de invalidar caché

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._inicializado = False
            return cls._instance

    def __init__(self):
        if self._inicializado:
            return
        
        self.observer = None
        self.carpeta_monitoreada = None
        self.activo = False
        self._inicializado = True
        
        # Caché de reglas
        self._reglas_cache = None
        self._reglas_cache_time = 0
        self._cache_lock = threading.Lock()

    def _obtener_reglas(self):
        """Obtiene las reglas activas desde la base de datos con caché."""
        import time as time_module
        
        # Verificar caché
        with self._cache_lock:
            if (self._reglas_cache is not None and 
                time_module.time() - self._reglas_cache_time < self.CACHE_TTL):
                return self._reglas_cache
        
        try:
            import django
            from django.db import connection
            django.setup()
            
            # Cerrar conexión antigua si existe (importante para threads)
            connection.close()
            
            from organizador.models import ReglaExtension
            
            reglas = list(ReglaExtension.objects.filter(
                activa=True,
                categoria__activa=True
            ).select_related('categoria'))
            
            resultado = [
                {
                    'extension': r.extension,
                    'carpeta_destino': r.categoria.carpeta_destino,
                    'categoria_id': r.categoria.id,
                    'categoria_nombre': r.categoria.nombre,
                }
                for r in reglas
            ]
            
            # Actualizar caché
            with self._cache_lock:
                self._reglas_cache = resultado
                self._reglas_cache_time = time_module.time()
            
            logger.debug(f"Reglas obtenidas y cacheadas: {len(resultado)}")
            return resultado
        except Exception as e:
            logger.error(f"Error obteniendo reglas: {e}")
            # Retornar caché si existe, incluso si está expirado
            if self._reglas_cache:
                return self._reglas_cache
            return []
    
    def _obtener_config(self):
        """Obtiene la configuración actual."""
        try:
            import django
            from django.db import connection
            django.setup()
            
            connection.close()
            
            from organizador.models import Configuracion
            
            config = Configuracion.get_configuracion()
            
            return {
                'renombrado_ia_activo': config.renombrado_ia_activo,
                'api_key_mistral': config.api_key_mistral,
                'activo': config.activo,
                'mover_automaticamente': config.mover_automaticamente,
            }
        except Exception as e:
            logger.error(f"Error obteniendo configuración: {e}")
            return {
                'renombrado_ia_activo': False,
                'api_key_mistral': None,
                'activo': True,
                'mover_automaticamente': True,
            }
        """Invalida el caché de reglas."""
        with self._cache_lock:
            self._reglas_cache = None
            self._reglas_cache_time = 0

    def _registrar_historial(self, **kwargs):
        """Registra un movimiento en el historial."""
        try:
            import django
            from django.db import connection
            django.setup()
            
            # Cerrar conexión antigua si existe (importante para threads)
            connection.close()
            
            from organizador.models import HistorialMovimiento, CategoriaArchivo
            
            categoria = None
            if kwargs.get('categoria_id'):
                try:
                    categoria = CategoriaArchivo.objects.get(pk=kwargs['categoria_id'])
                except CategoriaArchivo.DoesNotExist:
                    pass
            
            HistorialMovimiento.objects.create(
                nombre_archivo=kwargs['nombre_archivo'],
                extension=kwargs['extension'],
                ruta_origen=kwargs['ruta_origen'],
                ruta_destino=kwargs['ruta_destino'],
                categoria=categoria,
                exitoso=kwargs.get('exitoso', True),
                mensaje_error=kwargs.get('mensaje_error'),
                renombrado_por_ia=kwargs.get('renombrado_por_ia', False),
                nombre_original=kwargs.get('nombre_original'),
                razon_renombrado=kwargs.get('razon_renombrado')
            )
        except Exception as e:
            logger.error(f"Error registrando historial: {e}")

    def iniciar(self, carpeta=None):
        """Inicia el monitoreo de la carpeta de descargas."""
        if self.activo:
            logger.info("El monitor ya está activo")
            return True
        
        try:
            import django
            django.setup()
            from organizador.models import Configuracion
            
            if carpeta is None:
                config = Configuracion.get_configuracion()
                carpeta = config.carpeta_origen
            
            # Expandir ruta de usuario
            carpeta = os.path.expanduser(carpeta)
            
            if not os.path.exists(carpeta):
                logger.error(f"La carpeta no existe: {carpeta}")
                return False
            
            self.carpeta_monitoreada = carpeta
            
            # Crear handler y observer
            handler = OrganizadorHandler(
                reglas_callback=self._obtener_reglas,
                historial_callback=self._registrar_historial,
                config_callback=self._obtener_config
            )
            
            self.observer = Observer()
            self.observer.schedule(handler, carpeta, recursive=False)
            self.observer.start()
            
            self.activo = True
            logger.info(f"🚀 Monitor iniciado en: {carpeta}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error iniciando monitor: {e}")
            return False

    def detener(self):
        """Detiene el monitoreo."""
        if not self.activo or self.observer is None:
            logger.info("El monitor no está activo")
            return
        
        try:
            self.observer.stop()
            self.observer.join(timeout=5)
            self.observer = None
            self.activo = False
            logger.info("🛑 Monitor detenido")
        except Exception as e:
            logger.error(f"Error deteniendo monitor: {e}")

    def reiniciar(self, carpeta=None):
        """Reinicia el monitor con una nueva configuración."""
        self.detener()
        time.sleep(1)
        return self.iniciar(carpeta)

    def estado(self):
        """Retorna el estado actual del monitor."""
        return {
            'activo': self.activo,
            'carpeta_monitoreada': self.carpeta_monitoreada,
        }

    def ordenar_carpeta(self, carpeta=None):
        """
        Organiza todos los archivos existentes en la carpeta según las reglas.
        Retorna estadísticas del proceso.
        """
        import django
        from django.db import connection
        django.setup()
        connection.close()
        
        from organizador.models import Configuracion, ReglaExtension, HistorialMovimiento, CategoriaArchivo
        
        if carpeta is None:
            config = Configuracion.get_configuracion()
            carpeta = config.carpeta_origen
        
        carpeta = os.path.expanduser(carpeta)
        
        if not os.path.exists(carpeta):
            logger.error(f"La carpeta no existe: {carpeta}")
            return {'exito': False, 'error': 'La carpeta no existe', 'movidos': 0, 'errores': 0}
        
        # Obtener reglas activas
        reglas = list(ReglaExtension.objects.filter(
            activa=True,
            categoria__activa=True
        ).select_related('categoria'))
        
        # Crear diccionario de extensiones para búsqueda rápida
        reglas_dict = {
            r.extension: {
                'extension': r.extension,
                'carpeta_destino': r.categoria.carpeta_destino,
                'categoria_id': r.categoria.id,
                'categoria_nombre': r.categoria.nombre,
            }
            for r in reglas
        }
        
        logger.info(f"🗂️ Ordenando carpeta: {carpeta}")
        logger.info(f"📋 Reglas disponibles: {len(reglas_dict)}")
        
        movidos = 0
        errores = 0
        ignorados = 0
        
        # Recorrer todos los archivos en la carpeta
        for nombre_archivo in os.listdir(carpeta):
            ruta_archivo = os.path.join(carpeta, nombre_archivo)
            
            # Ignorar directorios
            if os.path.isdir(ruta_archivo):
                continue
            
            # Ignorar archivos temporales, ocultos y del sistema (sin contar)
            if (nombre_archivo.startswith('.') or 
                nombre_archivo.startswith('~') or
                nombre_archivo.endswith(('.tmp', '.crdownload', '.part', ':Zone.Identifier')) or
                nombre_archivo.lower() in ('thumbs.db', 'desktop.ini', 'autorun.inf', 'ntuser.dat', 'ntuser.ini')):
                continue  # No contar como ignorado, simplemente saltar
            
            # Ignorar archivos de zona de Windows (streams NTFS)
            if ':' in nombre_archivo:
                continue
            
            # Obtener extensión
            _, extension = os.path.splitext(nombre_archivo)
            extension = extension.lower().lstrip('.')
            
            # Archivos sin extensión - no contar
            if not extension:
                continue
            
            # Ignorar extensiones del sistema
            if extension in ('ini', 'db', 'dat', 'log', 'lnk'):
                # Solo contar si hay regla para ellos
                if extension not in reglas_dict:
                    continue
            
            # Buscar regla para esta extensión
            if extension not in reglas_dict:
                ignorados += 1
                logger.debug(f"⏭️ Ignorado (sin regla): {nombre_archivo}")
                continue
            
            regla = reglas_dict[extension]
            
            try:
                carpeta_destino = regla['carpeta_destino']
                
                # Crear carpeta destino si no existe
                os.makedirs(carpeta_destino, exist_ok=True)
                
                ruta_destino = os.path.join(carpeta_destino, nombre_archivo)
                
                # Manejar archivos duplicados
                if os.path.exists(ruta_destino):
                    base, ext = os.path.splitext(ruta_destino)
                    contador = 1
                    while os.path.exists(f"{base}({contador}){ext}"):
                        contador += 1
                    ruta_destino = f"{base}({contador}){ext}"
                
                # Mover archivo
                shutil.move(ruta_archivo, ruta_destino)
                movidos += 1
                
                logger.info(f"✅ Movido: {nombre_archivo} → {regla['categoria_nombre']}")
                
                # Registrar en historial
                try:
                    categoria = CategoriaArchivo.objects.get(pk=regla['categoria_id'])
                    HistorialMovimiento.objects.create(
                        nombre_archivo=nombre_archivo,
                        extension=extension,
                        ruta_origen=ruta_archivo,
                        ruta_destino=ruta_destino,
                        categoria=categoria,
                        exitoso=True
                    )
                except Exception as e:
                    logger.warning(f"Error registrando historial: {e}")
                
            except Exception as e:
                errores += 1
                logger.error(f"❌ Error moviendo {nombre_archivo}: {e}")
                
                # Registrar error en historial
                try:
                    HistorialMovimiento.objects.create(
                        nombre_archivo=nombre_archivo,
                        extension=extension,
                        ruta_origen=ruta_archivo,
                        ruta_destino=regla['carpeta_destino'],
                        exitoso=False,
                        mensaje_error=str(e)
                    )
                except:
                    pass
        
        logger.info(f"📊 Resultado: {movidos} movidos, {errores} errores, {ignorados} ignorados")
        
        return {
            'exito': True,
            'movidos': movidos,
            'errores': errores,
            'ignorados': ignorados
        }


# Instancia global del servicio
monitor_service = MonitorDescargasService()
