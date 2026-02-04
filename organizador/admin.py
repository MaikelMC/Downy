from django.contrib import admin
from .models import Configuracion, CategoriaArchivo, ReglaExtension, HistorialMovimiento


@admin.register(Configuracion)
class ConfiguracionAdmin(admin.ModelAdmin):
    list_display = ['carpeta_origen', 'activo', 'mover_automaticamente', 'fecha_actualizacion']


@admin.register(CategoriaArchivo)
class CategoriaArchivoAdmin(admin.ModelAdmin):
    list_display = ['icono', 'nombre', 'carpeta_destino', 'activa', 'orden']
    list_editable = ['activa', 'orden']
    ordering = ['orden']


@admin.register(ReglaExtension)
class ReglaExtensionAdmin(admin.ModelAdmin):
    list_display = ['extension', 'categoria', 'activa']
    list_filter = ['categoria', 'activa']
    list_editable = ['activa']


@admin.register(HistorialMovimiento)
class HistorialMovimientoAdmin(admin.ModelAdmin):
    list_display = ['nombre_archivo', 'extension', 'categoria', 'fecha_movimiento', 'exitoso']
    list_filter = ['exitoso', 'categoria', 'fecha_movimiento']
    search_fields = ['nombre_archivo']
    readonly_fields = ['nombre_archivo', 'extension', 'ruta_origen', 'ruta_destino', 
                       'categoria', 'fecha_movimiento', 'exitoso', 'mensaje_error']
