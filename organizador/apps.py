"""
Configuración de la aplicación del organizador.
Incluye detección automática de primer inicio y migración de rutas.
"""

from django.apps import AppConfig
import os
import re
import logging

logger = logging.getLogger(__name__)


class OrganizadorConfig(AppConfig):
    """Configuración de la aplicación Organizador."""
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'organizador'
    verbose_name = 'Organizador de Descargas'
    
    def ready(self):
        """
        Se ejecuta cuando Django carga la aplicación.
        Nota: La migración de rutas se realiza en run_desktop.py después de las migraciones
        para evitar warnings de acceso a base de datos durante la inicialización.
        """
        pass  # La migración se hace después del migrate en run_desktop.py
