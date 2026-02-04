from django.db import models
import os


class Configuracion(models.Model):
    """Configuración general del organizador."""
    carpeta_origen = models.CharField(
        max_length=500,
        default=os.path.expanduser('~/Downloads'),
        verbose_name='Carpeta de Descargas',
        help_text='Carpeta que será monitoreada para organizar archivos'
    )
    activo = models.BooleanField(
        default=True,
        verbose_name='Monitor Activo',
        help_text='Activa o desactiva el monitoreo automático'
    )
    mover_automaticamente = models.BooleanField(
        default=True,
        verbose_name='Mover automáticamente',
        help_text='Si está activo, mueve los archivos automáticamente. Si no, solo notifica.'
    )
    renombrado_ia_activo = models.BooleanField(
        default=False,
        verbose_name='Renombrado inteligente (IA)',
        help_text='Activa el renombrado automático de documentos basado en IA'
    )
    api_key_mistral = models.CharField(
        max_length=500,
        blank=True,
        null=True,
        verbose_name='API Key de Mistral AI',
        help_text='Clave API para usar el servicio de Mistral AI'
    )
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Configuración'
        verbose_name_plural = 'Configuraciones'

    def __str__(self):
        return f"Configuración - {'Activo' if self.activo else 'Inactivo'}"

    @classmethod
    def get_configuracion(cls):
        """Obtiene o crea la configuración única."""
        config, created = cls.objects.get_or_create(pk=1)
        return config


class CategoriaArchivo(models.Model):
    """Categorías para organizar archivos (ej: Imágenes, Documentos, etc.)."""
    nombre = models.CharField(
        max_length=100,
        unique=True,
        verbose_name='Nombre de la categoría'
    )
    carpeta_destino = models.CharField(
        max_length=500,
        verbose_name='Carpeta de destino',
        help_text='Ruta donde se moverán los archivos de esta categoría'
    )
    icono = models.CharField(
        max_length=50,
        default='📁',
        verbose_name='Icono',
        help_text='Emoji o icono para identificar la categoría'
    )
    activa = models.BooleanField(
        default=True,
        verbose_name='Categoría activa'
    )
    orden = models.IntegerField(
        default=0,
        verbose_name='Orden de visualización'
    )

    class Meta:
        verbose_name = 'Categoría de archivo'
        verbose_name_plural = 'Categorías de archivos'
        ordering = ['orden', 'nombre']

    def __str__(self):
        return f"{self.icono} {self.nombre}"


class ReglaExtension(models.Model):
    """Reglas que asocian extensiones de archivo con categorías."""
    extension = models.CharField(
        max_length=20,
        unique=True,
        verbose_name='Extensión',
        help_text='Extensión del archivo sin el punto (ej: pdf, jpg, exe)'
    )
    categoria = models.ForeignKey(
        CategoriaArchivo,
        on_delete=models.CASCADE,
        related_name='reglas',
        verbose_name='Categoría'
    )
    activa = models.BooleanField(
        default=True,
        verbose_name='Regla activa'
    )

    class Meta:
        verbose_name = 'Regla de extensión'
        verbose_name_plural = 'Reglas de extensiones'
        ordering = ['extension']

    def __str__(self):
        return f".{self.extension} → {self.categoria.nombre}"

    def save(self, *args, **kwargs):
        # Asegurar que la extensión esté en minúsculas y sin punto
        self.extension = self.extension.lower().lstrip('.')
        super().save(*args, **kwargs)


class AnalisisIA(models.Model):
    """Análisis pendientes de archivos por la IA de renombrado."""
    
    ESTADO_CHOICES = [
        ('pendiente', 'Pendiente de confirmación'),
        ('confirmado', 'Confirmado - en cola de procesamiento'),
        ('aplicado', 'Renombrado aplicado'),
        ('rechazado', 'Rechazado por usuario'),
        ('error', 'Error en el análisis'),
    ]
    
    ruta_archivo = models.CharField(
        max_length=500,
        verbose_name='Ruta del archivo',
        help_text='Ruta completa del archivo a analizar'
    )
    nombre_actual = models.CharField(
        max_length=255,
        verbose_name='Nombre actual'
    )
    nombre_sugerido = models.CharField(
        max_length=255,
        verbose_name='Nombre sugerido por IA'
    )
    razon_analisis = models.TextField(
        verbose_name='Razón del análisis',
        help_text='Explicación de por qué la IA sugiere este nombre'
    )
    contenido_resumido = models.TextField(
        blank=True,
        null=True,
        verbose_name='Contenido resumido',
        help_text='Primeros caracteres del contenido analizado'
    )
    
    estado = models.CharField(
        max_length=20,
        choices=ESTADO_CHOICES,
        default='pendiente',
        verbose_name='Estado del análisis'
    )
    
    fecha_analisis = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Fecha del análisis'
    )
    fecha_confirmacion = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name='Fecha de confirmación'
    )
    
    confianza_ia = models.IntegerField(
        default=50,
        verbose_name='Nivel de confianza',
        help_text='Confianza de la IA en el análisis (0-100)'
    )
    
    error_mensaje = models.TextField(
        blank=True,
        null=True,
        verbose_name='Mensaje de error'
    )
    
    class Meta:
        verbose_name = 'Análisis IA'
        verbose_name_plural = 'Análisis IA'
        ordering = ['-fecha_analisis']
    
    def __str__(self):
        estado_emoji = {
            'pendiente': '⏳',
            'confirmado': '✅',
            'aplicado': '🎉',
            'rechazado': '❌',
            'error': '⚠️',
        }
        return f"{estado_emoji.get(self.estado, '❓')} {self.nombre_actual} → {self.nombre_sugerido}"


class HistorialMovimiento(models.Model):
    """Historial de archivos movidos."""
    nombre_archivo = models.CharField(max_length=255, verbose_name='Nombre del archivo')
    extension = models.CharField(max_length=20, verbose_name='Extensión')
    ruta_origen = models.CharField(max_length=500, verbose_name='Ruta origen')
    ruta_destino = models.CharField(max_length=500, verbose_name='Ruta destino')
    categoria = models.ForeignKey(
        CategoriaArchivo,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='Categoría'
    )
    fecha_movimiento = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de movimiento')
    exitoso = models.BooleanField(default=True, verbose_name='Movimiento exitoso')
    mensaje_error = models.TextField(blank=True, null=True, verbose_name='Mensaje de error')
    
    # Campos para tracking de renombrado por IA
    renombrado_por_ia = models.BooleanField(
        default=False,
        verbose_name='Renombrado por IA',
        help_text='Indica si el archivo fue renombrado por el motor de IA'
    )
    nombre_original = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        verbose_name='Nombre original del archivo',
        help_text='Nombre que tenía el archivo antes del renombrado por IA'
    )
    razon_renombrado = models.TextField(
        blank=True,
        null=True,
        verbose_name='Razón del renombrado',
        help_text='Explicación de por qué se renombró el archivo'
    )

    class Meta:
        verbose_name = 'Historial de movimiento'
        verbose_name_plural = 'Historial de movimientos'
        ordering = ['-fecha_movimiento']

    def __str__(self):
        estado = '✅' if self.exitoso else '❌'
        ia_marker = '🤖' if self.renombrado_por_ia else ''
        return f"{estado} {ia_marker} {self.nombre_archivo} - {self.fecha_movimiento.strftime('%d/%m/%Y %H:%M')}"
