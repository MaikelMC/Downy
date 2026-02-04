"""
Servicio de inteligencia artificial para renombrado inteligente de documentos.
Utiliza Mistral AI para analizar el contenido de los documentos y generar
nombres de archivo más descriptivos que coincidan con el contenido real.

Características:
- Extrae texto de múltiples formatos (.docx, .pdf, .txt, .odt)
- Envía el contenido a Mistral AI para análisis
- Genera nombres descriptivos basados en el contenido
- Valida que el nombre actual no coincida con el contenido
- Thread-safe con manejo de errores robusto
"""

import os
import logging
import re
from pathlib import Path
from typing import Optional, Tuple, Dict
import threading

# Configurar logging
logger = logging.getLogger(__name__)
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

# Importaciones opcionales para diferentes formatos
try:
    from docx import Document as DocxDocument
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False
    logger.warning("python-docx no instalado: no se pueden procesar archivos .docx")

try:
    import PyPDF2
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False
    logger.warning("PyPDF2 no instalado: no se pueden procesar archivos .pdf")

try:
    from mistralai import Mistral
    MISTRAL_AVAILABLE = True
except ImportError:
    MISTRAL_AVAILABLE = False
    logger.warning("mistralai no instalado: funcionalidad de IA deshabilitada")


class ExtractorContenido:
    """Extrae contenido de diferentes tipos de documentos."""
    
    # Máximo de caracteres a extraer (para no sobrecargar a la IA)
    MAX_CARACTERES = 5000
    
    @staticmethod
    def extraer(ruta_archivo: str) -> Optional[str]:
        """
        Extrae el contenido de texto de un archivo.
        
        Args:
            ruta_archivo: Ruta al archivo
            
        Returns:
            Texto extraído o None si no se puede extraer
        """
        try:
            _, extension = os.path.splitext(ruta_archivo)
            extension = extension.lower()
            
            if extension == '.docx':
                return ExtractorContenido._extraer_docx(ruta_archivo)
            elif extension == '.pdf':
                return ExtractorContenido._extraer_pdf(ruta_archivo)
            elif extension in ['.txt', '.md']:
                return ExtractorContenido._extraer_txt(ruta_archivo)
            else:
                logger.info(f"Formato no soportado para extracción: {extension}")
                return None
                
        except Exception as e:
            logger.error(f"Error extrayendo contenido de {ruta_archivo}: {e}")
            return None
    
    @staticmethod
    def _extraer_docx(ruta: str) -> Optional[str]:
        """Extrae texto de archivo .docx"""
        if not DOCX_AVAILABLE:
            return None
        
        try:
            doc = DocxDocument(ruta)
            textos = []
            
            # Extraer párrafos
            for para in doc.paragraphs:
                if para.text.strip():
                    textos.append(para.text)
            
            # Extraer texto de tablas
            for tabla in doc.tables:
                for fila in tabla.rows:
                    for celda in fila.cells:
                        if celda.text.strip():
                            textos.append(celda.text)
            
            contenido = '\n'.join(textos)
            
            # Limitar a MAX_CARACTERES
            if len(contenido) > ExtractorContenido.MAX_CARACTERES:
                contenido = contenido[:ExtractorContenido.MAX_CARACTERES] + "..."
            
            return contenido if contenido.strip() else None
            
        except Exception as e:
            logger.error(f"Error leyendo .docx: {e}")
            return None
    
    @staticmethod
    def _extraer_pdf(ruta: str) -> Optional[str]:
        """Extrae texto de archivo .pdf"""
        if not PDF_AVAILABLE:
            return None
        
        try:
            textos = []
            with open(ruta, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                
                # Leer solo primeras 5 páginas para no sobrecargar
                num_paginas = min(5, len(reader.pages))
                
                for i in range(num_paginas):
                    pagina = reader.pages[i]
                    texto = pagina.extract_text()
                    if texto.strip():
                        textos.append(texto)
            
            contenido = '\n'.join(textos)
            
            # Limitar a MAX_CARACTERES
            if len(contenido) > ExtractorContenido.MAX_CARACTERES:
                contenido = contenido[:ExtractorContenido.MAX_CARACTERES] + "..."
            
            return contenido if contenido.strip() else None
            
        except Exception as e:
            logger.error(f"Error leyendo PDF: {e}")
            return None
    
    @staticmethod
    def _extraer_txt(ruta: str) -> Optional[str]:
        """Extrae texto de archivo .txt o .md"""
        try:
            with open(ruta, 'r', encoding='utf-8', errors='ignore') as f:
                contenido = f.read()
                
                # Limitar a MAX_CARACTERES
                if len(contenido) > ExtractorContenido.MAX_CARACTERES:
                    contenido = contenido[:ExtractorContenido.MAX_CARACTERES] + "..."
                
                return contenido if contenido.strip() else None
                
        except Exception as e:
            logger.error(f"Error leyendo archivo de texto: {e}")
            return None


class ServiceioRenombradoIA:
    """Servicio para renombrado inteligente de documentos usando Mistral AI."""
    
    # Caracteres inválidos en nombres de archivo de Windows
    CARACTERES_INVALIDOS = r'[<>:"/\\|?*]'
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Inicializa el servicio de IA.
        
        Args:
            api_key: Clave API de Mistral AI (si None, se lee de variable de entorno)
        """
        if not MISTRAL_AVAILABLE:
            logger.warning("Mistral AI no disponible")
            self.cliente = None
            return
        
        self.api_key = api_key or os.getenv('MISTRAL_API_KEY')
        
        if self.api_key:
            try:
                self.cliente = Mistral(api_key=self.api_key)
                logger.info("✅ Servicio Mistral AI inicializado correctamente")
            except Exception as e:
                logger.error(f"Error inicializando Mistral AI: {e}")
                self.cliente = None
        else:
            logger.warning("⚠️ API key de Mistral AI no configurada")
            self.cliente = None
    
    def esta_disponible(self) -> bool:
        """Verifica si el servicio de IA está disponible."""
        return self.cliente is not None
    
    def analizar_y_guardar(self, ruta_archivo: str) -> tuple:
        """
        Analiza un documento y guarda el análisis en la BD para confirmación del usuario.
        
        Args:
            ruta_archivo: Ruta del archivo a analizar
            
        Returns:
            Tuple (guardado, tiene_sugerencia)
            - guardado: True si el análisis se guardó/actualizó en BD
            - tiene_sugerencia: True si la IA propuso un nombre distinto al actual
        """
        if not self.esta_disponible():
            logger.warning(f"Servicio de IA no disponible para {ruta_archivo}")
            return False
        
        try:
            # Importar el modelo aquí para evitar circular imports
            from .models import AnalisisIA
            
            # Verificar que el archivo existe
            if not os.path.exists(ruta_archivo):
                logger.error(f"Archivo no existe: {ruta_archivo}")
                return False
            
            # Extraer contenido del documento
            contenido = ExtractorContenido.extraer(ruta_archivo)
            if not contenido:
                logger.info(f"No se pudo extraer contenido de {ruta_archivo}")
                return False
            
            # Obtener nombre actual
            nombre_actual = os.path.basename(ruta_archivo)
            nombre_sin_ext, extension = os.path.splitext(nombre_actual)
            
            # Enviar a Mistral AI
            nombre_sugerido, razon = self._generar_nombre_con_ia(
                contenido, 
                nombre_actual, 
                nombre_sin_ext
            )
            
            if nombre_sugerido and nombre_sugerido != nombre_sin_ext:
                nombre_con_ext = nombre_sugerido + extension
                
                # Guardar análisis en BD
                nombre_con_ext = nombre_sugerido + extension

                # Guardar o actualizar análisis en BD (evitar duplicados pendientes)
                analisis, created = AnalisisIA.objects.update_or_create(
                    ruta_archivo=ruta_archivo,
                    estado='pendiente',
                    defaults={
                        'nombre_actual': nombre_actual,
                        'nombre_sugerido': nombre_con_ext,
                        'razon_analisis': razon,
                        'contenido_resumido': contenido[:500],
                        'confianza_ia': 75,
                    }
                )

                logger.info(f"📝 Análisis guardado: {nombre_actual} → {nombre_con_ext} (id={analisis.id})")
                return True, True
            else:
                # Aunque no haya sugerencia diferente, crear o actualizar un análisis
                # para que el usuario vea que el archivo fue analizado y pueda revisar.
                razon_final = razon or 'El nombre actual parece apropiado para el contenido'
                nombre_con_ext = nombre_actual  # Mantener el nombre actual

                analisis, created = AnalisisIA.objects.update_or_create(
                    ruta_archivo=ruta_archivo,
                    estado='pendiente',
                    defaults={
                        'nombre_actual': nombre_actual,
                        'nombre_sugerido': nombre_con_ext,
                        'razon_analisis': razon_final,
                        'contenido_resumido': (contenido[:500] if contenido else ''),
                        'confianza_ia': 60,
                    }
                )

                logger.info(f"ℹ️ Análisis guardado (sin cambio sugerido): {nombre_actual} (id={analisis.id})")
                return True, False
            
        except Exception as e:
            logger.error(f"Error analizando archivo {ruta_archivo}: {e}")
            return False
    
    def analizar_y_renombrar(self, ruta_archivo: str) -> Tuple[Optional[str], Optional[str]]:
        """
        DEPRECADO: Usa analizar_y_guardar() en su lugar.
        Mantiene compatibilidad hacia atrás.
        
        Analiza un documento y genera un nombre apropiado si es necesario.
        
        Args:
            ruta_archivo: Ruta del archivo a analizar
            
        Returns:
            Tupla (nombre_sugerido, razon)
            - nombre_sugerido: Nombre nuevo si se debe renombrar, None si no hay cambios
            - razon: Explicación de por qué se sugiere el nuevo nombre
        """
        if not self.esta_disponible():
            return None, "Servicio de IA no disponible"
        
        try:
            # Extraer contenido del documento
            contenido = ExtractorContenido.extraer(ruta_archivo)
            if not contenido:
                logger.info(f"No se pudo extraer contenido de {ruta_archivo}")
                return None, "No se pudo extraer contenido"
            
            # Obtener nombre actual
            nombre_actual = os.path.basename(ruta_archivo)
            nombre_sin_ext, extension = os.path.splitext(nombre_actual)
            
            # Enviar a Mistral AI
            nombre_sugerido, razon = self._generar_nombre_con_ia(
                contenido, 
                nombre_actual, 
                nombre_sin_ext
            )
            
            if nombre_sugerido and nombre_sugerido != nombre_sin_ext:
                nombre_con_ext = nombre_sugerido + extension
                logger.info(f"📝 Renombre sugerido: {nombre_actual} → {nombre_con_ext}")
                logger.info(f"   Razón: {razon}")
                return nombre_con_ext, razon
            
            return None, "El nombre actual es apropiado para el contenido"
            
        except Exception as e:
            logger.error(f"Error analizando archivo {ruta_archivo}: {e}")
            return None, f"Error durante análisis: {str(e)}"
    
    def _generar_nombre_con_ia(
        self, 
        contenido: str, 
        nombre_actual: str,
        nombre_sin_ext: str
    ) -> Tuple[Optional[str], str]:
        """
        Usa Mistral AI para generar un nombre apropiado.
        
        Args:
            contenido: Contenido extraído del documento
            nombre_actual: Nombre actual del archivo
            nombre_sin_ext: Nombre sin extensión
            
        Returns:
            Tupla (nombre_sugerido, razon)
        """
        try:
            prompt = f"""Analiza este documento y sugiere un nombre descriptivo para el archivo.

Nombre actual del archivo: {nombre_actual}

Contenido del documento (primeros caracteres):
---
{contenido[:2000]}
---

Por favor responde EXACTAMENTE en este formato, sin incluir la extensión del archivo:
NOMBRE: [nuevo nombre descriptivo, máximo 50 caracteres, sin caracteres especiales]
RAZON: [breve explicación de por qué sugiere este nombre]
COINCIDE: [SI/NO - indica si el nombre actual coincide con el contenido]

Importante:
- El nombre debe ser descriptivo y reflejar el contenido real
- Usa guiones (-) en lugar de espacios
- Mantén el nombre conciso
- Si el nombre actual ya es descriptivo y coincide con el contenido, responde COINCIDE: SI
- No incluyas números de versión o fechas a menos que sean centrales al contenido"""

            mensaje = self.cliente.chat.complete(
                model="mistral-small",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.3,
                max_tokens=256
            )

            # Intentar extraer texto de la respuesta manejando varias formas posibles
            respuesta = None
            try:
                # Posibles estructuras: mensaje.content (list/dict), mensaje.text, mensaje.choices, mensaje.generations
                if hasattr(mensaje, 'content'):
                    cont = mensaje.content
                    if isinstance(cont, str):
                        respuesta = cont
                    elif isinstance(cont, (list, tuple)) and cont:
                        first = cont[0]
                        respuesta = getattr(first, 'text', None) or (first.get('text') if isinstance(first, dict) else None)

                if not respuesta and hasattr(mensaje, 'text'):
                    respuesta = mensaje.text

                if not respuesta and hasattr(mensaje, 'choices'):
                    choices = mensaje.choices
                    if isinstance(choices, (list, tuple)) and choices:
                        c = choices[0]
                        # choice may contain 'message' or 'text'
                        msg = getattr(c, 'message', None) or (c.get('message') if isinstance(c, dict) else None)
                        if isinstance(msg, dict):
                            # msg.content puede ser string o lista
                            content = msg.get('content')
                            if isinstance(content, str):
                                respuesta = content
                            elif isinstance(content, (list, tuple)) and content:
                                primera = content[0]
                                respuesta = primera.get('text') if isinstance(primera, dict) else getattr(primera, 'text', None)
                        else:
                            respuesta = getattr(msg, 'content', None) or getattr(msg, 'text', None) or getattr(c, 'text', None) or (c.get('text') if isinstance(c, dict) else None)

                if not respuesta and hasattr(mensaje, 'generations'):
                    gens = mensaje.generations
                    if isinstance(gens, (list, tuple)) and gens:
                        g = gens[0]
                        respuesta = getattr(g, 'text', None) or (g.get('text') if isinstance(g, dict) else None)

                if not respuesta:
                    # Fallback: serializar el objeto completo
                    respuesta = str(mensaje)

            except Exception as e:
                logger.error(f"Error parseando respuesta IA: {e}")
                logger.debug("Raw IA response: %r", mensaje)
                respuesta = str(mensaje)

            # Parsear la respuesta de forma defensiva
            nombre_sugerido = None
            razon = "Análisis completado por IA"

            try:
                for linea in (respuesta or '').split('\n'):
                    linea = linea.strip()
                    if not linea:
                        continue
                    if linea.upper().startswith('NOMBRE:'):
                        nombre_sugerido = linea.split(':', 1)[1].strip()
                        nombre_sugerido = re.sub(self.CARACTERES_INVALIDOS, '', nombre_sugerido)
                    elif linea.upper().startswith('RAZON:'):
                        razon = linea.split(':', 1)[1].strip()
                    elif linea.upper().startswith('COINCIDE:') and 'SI' in linea.upper():
                        return nombre_sin_ext, razon
            except Exception as e:
                logger.error(f"Error parseando líneas de respuesta IA: {e}")
                logger.debug("Respuesta IA usada para parseo: %s", respuesta)

            return nombre_sugerido, razon
            
        except Exception as e:
            logger.error(f"Error en llamada a Mistral AI: {e}")
            return None, f"Error en IA: {str(e)}"


# Instancia global del servicio (singleton)
_servicio_ia = None
_lock_ia = threading.Lock()


def obtener_servicio_ia(api_key: Optional[str] = None) -> ServiceioRenombradoIA:
    """
    Obtiene o crea la instancia singleton del servicio de IA.
    
    Args:
        api_key: Clave API de Mistral (opcional, se puede configurar después)
        
    Returns:
        Instancia del servicio de IA
    """
    global _servicio_ia
    
    if _servicio_ia is None:
        with _lock_ia:
            if _servicio_ia is None:
                _servicio_ia = ServiceioRenombradoIA(api_key)
    
    return _servicio_ia


def configurar_api_key(api_key: str) -> None:
    """Configura la API key para el servicio de IA."""
    global _servicio_ia
    
    with _lock_ia:
        _servicio_ia = ServiceioRenombradoIA(api_key)
