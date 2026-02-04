"""
Django settings for limpiador_descargas project.
"""

from pathlib import Path
import os
import sys

# Detectar si estamos ejecutando desde un ejecutable PyInstaller
if getattr(sys, 'frozen', False):
    # Ejecutable empaquetado - buscar templates en la carpeta temporal de PyInstaller
    import tempfile
    # PyInstaller extrae los archivos en sys._MEIPASS
    if hasattr(sys, '_MEIPASS'):
        BASE_DIR = Path(sys._MEIPASS)
    else:
        BASE_DIR = Path(sys.executable).resolve().parent
    
    # Carpeta de datos del usuario para almacenar la base de datos
    # En Windows: C:\Users\Usuario\AppData\Local\KinaryLimpiador
    # En otros: ~/.kinary_limpiador
    if os.name == 'nt':
        USER_DATA_DIR = Path(os.environ.get('LOCALAPPDATA', os.path.expanduser('~'))) / 'KinaryLimpiador'
    else:
        USER_DATA_DIR = Path.home() / '.kinary_limpiador'
    
    # Crear la carpeta si no existe
    USER_DATA_DIR.mkdir(parents=True, exist_ok=True)
else:
    # Modo desarrollo
    BASE_DIR = Path(__file__).resolve().parent.parent
    USER_DATA_DIR = BASE_DIR  # En desarrollo, usar la misma carpeta del proyecto

# SECURITY WARNING: keep the secret key used in production secret!
# En producción, generar una clave única por instalación
import hashlib
if getattr(sys, 'frozen', False):
    # En producción, usar una clave basada en el nombre de usuario (única por instalación)
    _user_seed = os.path.expanduser('~') + 'kinary-limpiador-2026'
    SECRET_KEY = hashlib.sha256(_user_seed.encode()).hexdigest()
    DEBUG = False  # Desactivar debug en producción para mejor rendimiento
else:
    SECRET_KEY = 'django-insecure-limpiador-descargas-local-dev-key-change-in-production'
    DEBUG = True

ALLOWED_HOSTS = ['localhost', '127.0.0.1']

# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'organizador.apps.OrganizadorConfig',  # Usa AppConfig para migración automática de rutas
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'limpiador_descargas.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'limpiador_descargas.wsgi.application'

# Database
# La base de datos se guarda en la carpeta del usuario, no en la instalación
# Esto permite que cada usuario tenga su propia configuración
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': USER_DATA_DIR / 'db.sqlite3',
    }
}

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Internationalization
LANGUAGE_CODE = 'es-es'
TIME_ZONE = 'Europe/Madrid'
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = 'static/'
STATICFILES_DIRS = [BASE_DIR / 'static']

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Configuración del organizador de descargas
DEFAULT_DOWNLOADS_FOLDER = os.path.expanduser('~/Downloads')

# ============================================
# OPTIMIZACIONES DE RENDIMIENTO
# ============================================

# Desactivar logging de peticiones en producción
if not DEBUG:
    LOGGING = {
        'version': 1,
        'disable_existing_loggers': False,
        'handlers': {
            'null': {
                'class': 'logging.NullHandler',
            },
        },
        'loggers': {
            'django.request': {
                'handlers': ['null'],
                'level': 'ERROR',
                'propagate': False,
            },
            'django.server': {
                'handlers': ['null'],
                'level': 'ERROR',
                'propagate': False,
            },
        },
    }

# ============================================
# CONFIGURACIÓN DE SEGURIDAD
# ============================================

# Protección de sesiones
SESSION_ENGINE = 'django.contrib.sessions.backends.cache'
SESSION_COOKIE_HTTPONLY = True  # Evita acceso JavaScript a la cookie de sesión
SESSION_COOKIE_SAMESITE = 'Lax'  # Protección contra CSRF cross-site
SESSION_COOKIE_AGE = 86400  # 24 horas

# Protección CSRF
CSRF_COOKIE_HTTPONLY = False  # Necesario para JavaScript AJAX
CSRF_COOKIE_SAMESITE = 'Lax'

# Seguridad XSS
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'  # Previene clickjacking

# En producción (ejecutable empaquetado)
if not DEBUG:
    # HTTPS no aplica para app local, pero dejamos otras protecciones
    SESSION_COOKIE_SECURE = False  # App local sin HTTPS
    CSRF_COOKIE_SECURE = False  # App local sin HTTPS

CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        'LOCATION': 'kinary-limpiador-cache',
    }
}

# Optimización de templates en producción
if not DEBUG:
    TEMPLATES[0]['OPTIONS']['loaders'] = [
        ('django.template.loaders.cached.Loader', [
            'django.template.loaders.filesystem.Loader',
            'django.template.loaders.app_directories.Loader',
        ]),
    ]
    # Quitar APP_DIRS cuando se usa el loader cached
    TEMPLATES[0]['APP_DIRS'] = False

