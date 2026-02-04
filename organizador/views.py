from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.utils.html import escape
from .models import Configuracion, CategoriaArchivo, ReglaExtension, HistorialMovimiento, AnalisisIA
from .services import monitor_service
from .ai_service import obtener_servicio_ia, MISTRAL_AVAILABLE
import os
import platform
import subprocess
import re

# Soporte para selector de carpetas en Windows (local)
try:
    import tkinter as tk
    from tkinter import filedialog
    TK_AVAILABLE = True
except Exception:
    TK_AVAILABLE = False


def sanitize_path(path: str) -> str:
    """Sanitiza una ruta de archivo para evitar inyecciones."""
    if not path:
        return ''
    # Expandir ~ y normalizar
    path = os.path.expanduser(path.strip())
    # Remover caracteres peligrosos
    path = re.sub(r'[<>"|?*]', '', path)
    # Prevenir path traversal
    path = os.path.normpath(path)
    return path


def sanitize_text(text: str, max_length: int = 255) -> str:
    """Sanitiza texto de entrada."""
    if not text:
        return ''
    text = text.strip()[:max_length]
    return escape(text)


def dashboard(request):
    """Vista principal del dashboard (optimizada)."""
    config = Configuracion.get_configuracion()
    
    # Usar select_related para reducir consultas N+1
    categorias = CategoriaArchivo.objects.filter(activa=True).prefetch_related('reglas')
    
    # Solo las últimas 5 actividades - usar only() para cargar menos campos
    historial = HistorialMovimiento.objects.select_related('categoria').only(
        'nombre_archivo', 'extension', 'exitoso', 'fecha_movimiento', 
        'categoria__nombre', 'categoria__icono'
    )[:5]
    
    estado_monitor = monitor_service.estado()
    
    # Estadísticas con consultas optimizadas (una sola consulta agregada)
    from django.db.models import Count, Q
    stats = HistorialMovimiento.objects.aggregate(
        total_movidos=Count('id', filter=Q(exitoso=True)),
        total_errores=Count('id', filter=Q(exitoso=False))
    )
    
    context = {
        'config': config,
        'categorias': categorias,
        'historial': historial,
        'estado_monitor': estado_monitor,
        'total_movidos': stats['total_movidos'],
        'total_errores': stats['total_errores'],
    }
    return render(request, 'organizador/dashboard.html', context)


def configuracion(request):
    """Vista para editar la configuración general."""
    config = Configuracion.get_configuracion()
    
    if request.method == 'POST':
        carpeta_origen = request.POST.get('carpeta_origen', '').strip()
        activo = request.POST.get('activo') == 'on'
        mover_automaticamente = request.POST.get('mover_automaticamente') == 'on'
        
        # Sanitizar y expandir carpeta
        carpeta_origen = sanitize_path(carpeta_origen)
        
        # Validación de seguridad: no permitir rutas del sistema
        rutas_prohibidas = ['C:\\Windows', 'C:\\Program Files', '/etc', '/usr', '/bin', '/sys']
        for ruta_prohibida in rutas_prohibidas:
            if carpeta_origen.lower().startswith(ruta_prohibida.lower()):
                messages.error(request, f'No se permite usar carpetas del sistema: {ruta_prohibida}')
                return render(request, 'organizador/configuracion.html', {'config': config})
        
        if not os.path.exists(carpeta_origen):
            messages.error(request, f'La carpeta no existe: {carpeta_origen}')
        else:
            config.carpeta_origen = carpeta_origen
            config.activo = activo
            config.mover_automaticamente = mover_automaticamente
            config.save()
            
            # Reiniciar monitor si está activo
            if monitor_service.activo:
                monitor_service.reiniciar(carpeta_origen)
            
            messages.success(request, 'Configuración guardada correctamente')
            return redirect('organizador:configuracion')
    
    return render(request, 'organizador/configuracion.html', {'config': config})


def categorias(request):
    """Vista para gestionar categorías."""
    categorias_lista = CategoriaArchivo.objects.all().prefetch_related('reglas')
    return render(request, 'organizador/categorias.html', {'categorias': categorias_lista})


def categoria_crear(request):
    """Vista para crear una nueva categoría."""
    if request.method == 'POST':
        nombre = request.POST.get('nombre', '').strip()
        carpeta_destino = request.POST.get('carpeta_destino', '').strip()
        icono = request.POST.get('icono', '📁').strip()
        extensiones = request.POST.get('extensiones', '').strip()
        
        if not nombre or not carpeta_destino:
            messages.error(request, 'Nombre y carpeta de destino son requeridos')
        else:
            # Expandir ruta
            carpeta_destino = os.path.expanduser(carpeta_destino)
            
            categoria = CategoriaArchivo.objects.create(
                nombre=nombre,
                carpeta_destino=carpeta_destino,
                icono=icono
            )
            
            # Procesar extensiones
            if extensiones:
                ext_list = [e.strip().lower().lstrip('.') for e in extensiones.split(',') if e.strip()]
                extensiones_reasignadas = []
                for ext in ext_list:
                    # Buscar si la extensión ya existe
                    regla_existente = ReglaExtension.objects.filter(extension=ext).first()
                    if regla_existente:
                        # Si existe, reasignarla a esta nueva categoría
                        categoria_anterior = regla_existente.categoria.nombre
                        regla_existente.categoria = categoria
                        regla_existente.save()
                        extensiones_reasignadas.append(f".{ext} (antes en {categoria_anterior})")
                    else:
                        # Si no existe, crear nueva
                        ReglaExtension.objects.create(
                            extension=ext,
                            categoria=categoria
                        )
                
                if extensiones_reasignadas:
                    messages.warning(request, f'Extensiones reasignadas: {", ".join(extensiones_reasignadas)}')
            
            # Reiniciar monitor para aplicar cambios
            if monitor_service.activo:
                monitor_service.reiniciar()
            
            messages.success(request, f'Categoría "{nombre}" creada correctamente')
            return redirect('organizador:categorias')
    
    return render(request, 'organizador/categoria_form.html', {'categoria': None})


def categoria_editar(request, pk):
    """Vista para editar una categoría existente."""
    categoria = get_object_or_404(CategoriaArchivo, pk=pk)
    
    if request.method == 'POST':
        categoria.nombre = request.POST.get('nombre', '').strip()
        categoria.carpeta_destino = os.path.expanduser(request.POST.get('carpeta_destino', '').strip())
        categoria.icono = request.POST.get('icono', '📁').strip()
        categoria.activa = request.POST.get('activa') == 'on'
        categoria.save()
        
        # Procesar extensiones DESPUÉS de guardar la categoría
        extensiones_actuales = set(categoria.reglas.values_list('extension', flat=True))
        extensiones_nuevas_str = request.POST.get('extensiones', '').strip()
        extensiones_nuevas = set()
        
        if extensiones_nuevas_str:
            extensiones_nuevas = {e.strip().lower().lstrip('.') for e in extensiones_nuevas_str.split(',') if e.strip()}
        
        # Eliminar extensiones que ya no están en esta categoría
        for ext in extensiones_actuales - extensiones_nuevas:
            ReglaExtension.objects.filter(extension=ext, categoria=categoria).delete()
        
        # Agregar nuevas extensiones (reasignándolas si ya existen en otra categoría)
        extensiones_reasignadas = []
        for ext in extensiones_nuevas - extensiones_actuales:
            # Buscar si la extensión ya existe en OTRA categoría
            regla_existente = ReglaExtension.objects.filter(extension=ext).exclude(categoria=categoria).first()
            if regla_existente:
                # Si existe en otra categoría, reasignarla a esta
                categoria_anterior = regla_existente.categoria.nombre
                regla_existente.categoria = categoria
                regla_existente.save()
                extensiones_reasignadas.append(f".{ext} (antes en {categoria_anterior})")
            else:
                # Si no existe, crear nueva
                ReglaExtension.objects.create(
                    extension=ext,
                    categoria=categoria
                )
        
        if extensiones_reasignadas:
            messages.warning(request, f'Extensiones reasignadas: {", ".join(extensiones_reasignadas)}')
        
        # Reiniciar monitor para aplicar cambios
        if monitor_service.activo:
            monitor_service.reiniciar()
        
        messages.success(request, f'Categoría "{categoria.nombre}" actualizada')
        return redirect('organizador:categorias')
    
    return render(request, 'organizador/categoria_form.html', {'categoria': categoria})


@require_POST
def categoria_eliminar(request, pk):
    """Eliminar una categoría."""
    categoria = get_object_or_404(CategoriaArchivo, pk=pk)
    nombre = categoria.nombre
    categoria.delete()
    
    # Reiniciar monitor para aplicar cambios
    if monitor_service.activo:
        monitor_service.reiniciar()
    
    messages.success(request, f'Categoría "{nombre}" eliminada')
    return redirect('organizador:categorias')


def api_seleccionar_carpeta(request):
    """Abre un selector de carpetas del sistema y devuelve la ruta seleccionada.

    Nota: Este diálogo se ejecuta en el servidor local (tu PC). Funciona
    en entornos locales y mostrará una ventana del sistema operativo.
    """
    initial_dir = request.GET.get('initial') or os.path.expanduser('~')

    # Preferir PowerShell en Windows (más confiable que tkinter en ciertos entornos)
    if platform.system().lower() == 'windows':
        try:
            # Script optimizado con Windows Forms - carga rápida
            ps_script = f'''
[void][System.Reflection.Assembly]::LoadWithPartialName("System.Windows.Forms")
$f = New-Object System.Windows.Forms.FolderBrowserDialog
$f.SelectedPath = "{initial_dir.replace('"', '`"')}"
$f.Description = "Selecciona una carpeta"
$f.ShowNewFolderButton = $true
# Crear form TopMost para que aparezca al frente
$top = New-Object System.Windows.Forms.Form
$top.TopMost = $true
[void]$f.ShowDialog($top)
$top.Dispose()
Write-Output $f.SelectedPath
'''
            
            # Crear info de proceso para ocultar la ventana de PowerShell
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            startupinfo.wShowWindow = 0  # SW_HIDE
            
            result = subprocess.run([
                'powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-STA', '-Command', ps_script
            ], capture_output=True, text=True, startupinfo=startupinfo, creationflags=subprocess.CREATE_NO_WINDOW)

            if result.returncode != 0:
                return JsonResponse({'ok': False, 'error': result.stderr.strip() or 'Error al abrir el diálogo'}, status=500)
            path = result.stdout.strip()
            if not path:
                return JsonResponse({'ok': False, 'cancelled': True})
            return JsonResponse({'ok': True, 'path': path})
        except Exception as e:
            return JsonResponse({'ok': False, 'error': str(e)}, status=500)

    # Fallback a tkinter si no es Windows y tkinter está disponible
    if TK_AVAILABLE:
        try:
            root = tk.Tk()
            root.withdraw()
            carpeta = filedialog.askdirectory(initialdir=initial_dir, title='Selecciona una carpeta')
            root.destroy()
            if not carpeta:
                return JsonResponse({'ok': False, 'cancelled': True})
            return JsonResponse({'ok': True, 'path': carpeta})
        except Exception as e:
            return JsonResponse({'ok': False, 'error': str(e)}, status=500)

    return JsonResponse({'ok': False, 'error': 'Selector de carpetas no disponible en este entorno'}, status=400)


def historial(request):
    """Vista del historial de movimientos (optimizada con paginación implícita)."""
    # Limitar a los últimos 100 registros para mejor rendimiento
    # Si se necesita más, implementar paginación real
    historial_lista = HistorialMovimiento.objects.select_related('categoria').only(
        'nombre_archivo', 'extension', 'ruta_origen', 'ruta_destino',
        'exitoso', 'fecha_movimiento', 'mensaje_error',
        'categoria__nombre', 'categoria__icono'
    )[:100]
    # Incluir las categorías para poblar el selector de filtro
    from .models import CategoriaArchivo
    categorias = CategoriaArchivo.objects.all()
    return render(request, 'organizador/historial.html', {
        'historial': historial_lista,
        'categorias': categorias,
    })


def acerca(request):
    """Vista con información de Kinary y versión Premium."""
    return render(request, 'organizador/acerca.html')


def configurar_ia(request):
    """Vista para configurar la IA de renombrado."""
    config = Configuracion.get_configuracion()
    
    # Importar el servicio de IA para verificar disponibilidad
    try:
        from .ai_service import obtener_servicio_ia, MISTRAL_AVAILABLE
        ia_disponible = MISTRAL_AVAILABLE
    except ImportError:
        ia_disponible = False
    
    if request.method == 'POST':
        renombrado_ia_activo = request.POST.get('renombrado_ia_activo') == 'on'
        api_key_mistral = request.POST.get('api_key_mistral', '').strip()
        
        # Validación de seguridad del API key
        if api_key_mistral:
            # Verificar longitud razonable (las API keys de Mistral son ~32-64 caracteres)
            if len(api_key_mistral) > 256:
                messages.error(request, 'La API key proporcionada es demasiado larga')
                return render(request, 'organizador/configurar_ia.html', {
                    'config': config,
                    'ia_disponible': ia_disponible,
                    'api_key_guardada': bool(config.api_key_mistral),
                })
            # Solo permitir caracteres alfanuméricos y algunos especiales típicos de API keys
            if not re.match(r'^[a-zA-Z0-9_\-]+$', api_key_mistral):
                messages.error(request, 'La API key contiene caracteres no válidos')
                return render(request, 'organizador/configurar_ia.html', {
                    'config': config,
                    'ia_disponible': ia_disponible,
                    'api_key_guardada': bool(config.api_key_mistral),
                })
        
        # Validar que si activan la IA, proporcionen una API key
        if renombrado_ia_activo and not api_key_mistral and not config.api_key_mistral:
            messages.error(request, 'Debes proporcionar una API key de Mistral AI')
        else:
            config.renombrado_ia_activo = renombrado_ia_activo
            if api_key_mistral:
                config.api_key_mistral = api_key_mistral
            config.save()
            
            # Reinicializar el servicio de IA con la nueva API key si se proporciona
            if renombrado_ia_activo and api_key_mistral:
                try:
                    from .ai_service import configurar_api_key
                    configurar_api_key(api_key_mistral)
                    messages.success(request, 'IA configurada correctamente. El renombrado inteligente está activo.')
                except Exception as e:
                    messages.warning(request, f'Error configurando IA: {str(e)}. Los archivos se organizarán normalmente.')
            else:
                messages.success(request, 'Configuración guardada')
            
            return redirect('organizador:configurar_ia')
    
    context = {
        'config': config,
        'ia_disponible': ia_disponible,
        'api_key_guardada': bool(config.api_key_mistral),
    }
    return render(request, 'organizador/configurar_ia.html', context)


# API endpoints para control del monitor
@require_POST
def api_monitor_iniciar(request):
    """Inicia el monitor de descargas."""
    resultado = monitor_service.iniciar()
    estado = monitor_service.estado()
    return JsonResponse({
        'ok': resultado,
        'activo': estado['activo'],
        'mensaje': 'Monitor iniciado correctamente' if resultado else 'Error al iniciar el monitor'
    })


@require_POST
def api_monitor_detener(request):
    """Detiene el monitor de descargas."""
    monitor_service.detener()
    estado = monitor_service.estado()
    return JsonResponse({
        'ok': True,
        'activo': estado['activo'],
        'mensaje': 'Monitor detenido'
    })


def api_monitor_estado(request):
    """Obtiene el estado del monitor."""
    estado = monitor_service.estado()
    return JsonResponse({
        'ok': True,
        'activo': estado['activo'],
        'carpeta_monitoreada': estado['carpeta_monitoreada']
    })


@require_POST
def api_ordenar_carpeta(request):
    """Organiza todos los archivos existentes en la carpeta de descargas."""
    import logging
    logger = logging.getLogger(__name__)
    try:
        logger.info("Iniciando ordenar_carpeta...")
        resultado = monitor_service.ordenar_carpeta()
        logger.info(f"Resultado ordenar_carpeta: {resultado}")
        return JsonResponse({
            'ok': resultado.get('exito', True),
            'movidos': resultado.get('movidos', 0),
            'errores': resultado.get('errores', 0),
            'ignorados': resultado.get('ignorados', 0),
            'mensaje': f"Se movieron {resultado.get('movidos', 0)} archivo(s)"
        })
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Error en api_ordenar_carpeta: {str(e)}", exc_info=True)
        return JsonResponse({
            'ok': False,
            'movidos': 0,
            'errores': 1,
            'ignorados': 0,
            'mensaje': f'Error: {str(e)}'
        })


@require_POST
def api_categoria_toggle(request, pk):
    """Toggle para activar/desactivar una categoría."""
    import json
    
    categoria = get_object_or_404(CategoriaArchivo, pk=pk)
    
    try:
        data = json.loads(request.body)
        categoria.activa = data.get('activa', not categoria.activa)
        categoria.save()
        return JsonResponse({'exito': True, 'activa': categoria.activa})
    except Exception as e:
        return JsonResponse({'exito': False, 'error': str(e)}, status=400)


# Vistas para el Dashboard de IA

def dashboard_ia(request):
    """Vista para el dashboard de análisis de IA (renombrado inteligente)."""
    from .models import AnalisisIA
    
    config = Configuracion.get_configuracion()
    
    # Análisis pendientes de confirmación
    analisis_pendientes = AnalisisIA.objects.filter(estado='pendiente').order_by('-fecha_analisis')
    
    # Análisis confirmados pero no procesados
    analisis_confirmados = AnalisisIA.objects.filter(estado='confirmado').order_by('-fecha_confirmacion')
    
    # Análisis aplicados (últimos 20)
    analisis_aplicados = AnalisisIA.objects.filter(estado='aplicado')[:20]
    
    # Análisis rechazados (últimos 10)
    analisis_rechazados = AnalisisIA.objects.filter(estado='rechazado')[:10]
    
    context = {
        'config': config,
        'analisis_pendientes': analisis_pendientes,
        'analisis_confirmados': analisis_confirmados,
        'analisis_aplicados': analisis_aplicados,
        'analisis_rechazados': analisis_rechazados,
        'total_pendientes': analisis_pendientes.count(),
        'total_confirmados': analisis_confirmados.count(),
        'total_aplicados': AnalisisIA.objects.filter(estado='aplicado').count(),
    }
    
    return render(request, 'organizador/dashboard_ia.html', context)


def api_analisis_ia_listar(request):
    """API para obtener análisis en un estado específico."""
    from django.core.paginator import Paginator
    
    estado = request.GET.get('estado', 'pendiente')
    pagina = request.GET.get('page', 1)
    
    # Validar estado
    estados_validos = ['pendiente', 'confirmado', 'aplicado', 'rechazado', 'error']
    if estado not in estados_validos:
        return JsonResponse({'ok': False, 'error': 'Estado inválido'}, status=400)
    
    # Obtener análisis
    query = AnalisisIA.objects.filter(estado=estado).order_by('-fecha_analisis')
    paginator = Paginator(query, 10)
    
    try:
        page_obj = paginator.page(pagina)
    except:
        return JsonResponse({'ok': False, 'error': 'Página no existe'}, status=404)
    
    analisis_list = []
    for analisis in page_obj:
        analisis_list.append({
            'id': analisis.id,
            'nombre_actual': analisis.nombre_actual,
            'nombre_sugerido': analisis.nombre_sugerido,
            'razon': analisis.razon_analisis,
            'estado': analisis.estado,
            'confianza': analisis.confianza_ia,
            'fecha': analisis.fecha_analisis.strftime('%d/%m/%Y %H:%M'),
            'contenido_resumido': analisis.contenido_resumido[:200] + '...' if len(analisis.contenido_resumido or '') > 200 else analisis.contenido_resumido,
        })
    
    return JsonResponse({
        'ok': True,
        'estado': estado,
        'total': paginator.count,
        'pagina': pagina,
        'total_paginas': paginator.num_pages,
        'analisis': analisis_list
    })


@require_POST
def api_analisis_ia_confirmar(request):
    """API para confirmar un análisis de IA."""
    import json
    from datetime import datetime
    
    try:
        data = json.loads(request.body)
        analisis_id = data.get('id')
        
        analisis = get_object_or_404(AnalisisIA, pk=analisis_id)
        
        if analisis.estado != 'pendiente':
            return JsonResponse({
                'ok': False,
                'error': f'No se puede confirmar análisis en estado "{analisis.estado}"'
            }, status=400)
        
        # Cambiar estado a confirmado
        analisis.estado = 'confirmado'
        analisis.fecha_confirmacion = datetime.now()
        analisis.save()

        # Obtener configuración para decidir si aplicar de inmediato
        config = Configuracion.get_configuracion()

        # Si la configuración permite mover automáticamente, intentar aplicar ahora
        if config.mover_automaticamente:
            try:
                resultado_aplicar = _aplicar_analisis_obj(analisis)
                if resultado_aplicar.get('ok'):
                    return JsonResponse({
                        'ok': True,
                        'mensaje': f'Análisis de "{analisis.nombre_actual}" confirmado y aplicado.',
                        'nuevo_estado': 'aplicado',
                        'ruta_nueva': resultado_aplicar.get('ruta_nueva')
                    })
                else:
                    # Si no se pudo aplicar ahora, devolver confirmado y mensaje
                    return JsonResponse({
                        'ok': True,
                        'mensaje': f'Análisis de "{analisis.nombre_actual}" confirmado. No se pudo aplicar ahora: {resultado_aplicar.get("error")}',
                        'nuevo_estado': 'confirmado'
                    })
            except Exception as e:
                return JsonResponse({
                    'ok': True,
                    'mensaje': f'Análisis de "{analisis.nombre_actual}" confirmado. Error aplicando ahora: {str(e)}',
                    'nuevo_estado': 'confirmado'
                })

        return JsonResponse({
            'ok': True,
            'mensaje': f'Análisis de "{analisis.nombre_actual}" confirmado. Será procesado en breve.',
            'nuevo_estado': 'confirmado'
        })
    except AnalisisIA.DoesNotExist:
        return JsonResponse({'ok': False, 'error': 'Análisis no encontrado'}, status=404)
    except Exception as e:
        return JsonResponse({'ok': False, 'error': str(e)}, status=400)


@require_POST
def api_analisis_ia_rechazar(request):
    """API para rechazar un análisis de IA."""
    import json
    
    try:
        data = json.loads(request.body)
        analisis_id = data.get('id')
        
        analisis = get_object_or_404(AnalisisIA, pk=analisis_id)
        
        if analisis.estado != 'pendiente':
            return JsonResponse({
                'ok': False,
                'error': f'No se puede rechazar análisis en estado "{analisis.estado}"'
            }, status=400)
        
        # Cambiar estado a rechazado
        analisis.estado = 'rechazado'
        analisis.save()
        
        return JsonResponse({
            'ok': True,
            'mensaje': f'Análisis de "{analisis.nombre_actual}" rechazado. El archivo mantendrá su nombre actual.',
            'nuevo_estado': 'rechazado'
        })
    except AnalisisIA.DoesNotExist:
        return JsonResponse({'ok': False, 'error': 'Análisis no encontrado'}, status=404)
    except Exception as e:
        return JsonResponse({'ok': False, 'error': str(e)}, status=400)


@require_POST
def api_analisis_ia_aplicar(request):
    """API para aplicar un análisis confirmado (renombrar archivo real)."""
    import json
    
    try:
        data = json.loads(request.body)
        analisis_id = data.get('id')
        
        analisis = get_object_or_404(AnalisisIA, pk=analisis_id)

        # Use shared helper to apply
        resultado = _aplicar_analisis_obj(analisis)
        if resultado.get('ok'):
            return JsonResponse({
                'ok': True,
                'mensaje': resultado.get('mensaje'),
                'nuevo_estado': resultado.get('nuevo_estado'),
                'ruta_nueva': resultado.get('ruta_nueva')
            })
        else:
            return JsonResponse({
                'ok': False,
                'error': resultado.get('error')
            }, status=400)
    
    except AnalisisIA.DoesNotExist:
        return JsonResponse({'ok': False, 'error': 'Análisis no encontrado'}, status=404)
    except Exception as e:
        return JsonResponse({'ok': False, 'error': str(e)}, status=400)


@require_POST
def api_analisis_ia_analizar_carpeta(request):
    """API para analizar todos los documentos en la carpeta de descargas con IA."""
    
    try:
        config = Configuracion.get_configuracion()
        
        if not config.renombrado_ia_activo:
            return JsonResponse({
                'ok': False,
                'error': 'El renombrado inteligente no está activo'
            }, status=400)
        
        # Obtener el servicio de IA
        ia_service = obtener_servicio_ia(config.api_key_mistral)
        
        if not ia_service.esta_disponible():
            return JsonResponse({
                'ok': False,
                'error': 'Servicio de IA no disponible'
            }, status=400)
        
        # Extensiones de documento a analizar
        extensiones_documento = {'.pdf', '.docx', '.doc', '.txt', '.odt', '.xlsx', '.xls'}
        
        # Analizar archivos en la carpeta de origen
        carpeta_origen = os.path.expanduser(config.carpeta_origen)
        
        if not os.path.exists(carpeta_origen):
            return JsonResponse({
                'ok': False,
                'error': f'La carpeta no existe: {carpeta_origen}'
            }, status=400)
        
        archivos_analizados = 0
        archivos_con_sugerencia = 0
        errores = 0
        
        # Iterar archivos en la carpeta
        try:
            for archivo in os.listdir(carpeta_origen):
                ruta_completa = os.path.join(carpeta_origen, archivo)
                
                # Solo procesar archivos (no carpetas)
                if not os.path.isfile(ruta_completa):
                    continue
                
                # Solo procesar documentos
                _, extension = os.path.splitext(archivo)
                if extension.lower() not in extensiones_documento:
                    continue
                
                archivos_analizados += 1
                
                # Analizar archivo
                resultado_analisis = ia_service.analizar_y_guardar(ruta_completa)
                # resultado_analisis -> (guardado, tiene_sugerencia)
                if isinstance(resultado_analisis, tuple):
                    guardado, tiene_sugerencia = resultado_analisis
                else:
                    # Compatibilidad por si el servicio retorna solo boolean
                    guardado = bool(resultado_analisis)
                    tiene_sugerencia = False

                if guardado and tiene_sugerencia:
                    archivos_con_sugerencia += 1
        
        except Exception as e:
            errores += 1
        
        return JsonResponse({
            'ok': True,
            'mensaje': f'Análisis completado: {archivos_con_sugerencia} sugerencias de {archivos_analizados} archivos analizados',
            'archivos_analizados': archivos_analizados,
            'archivos_con_sugerencia': archivos_con_sugerencia,
            'errores': errores
        })
    
    except Exception as e:
        return JsonResponse({'ok': False, 'error': str(e)}, status=400)


def _aplicar_analisis_obj(analisis):
    """Helper to apply a rename for an AnalisisIA instance.

    Returns a dict with keys: ok (bool), mensaje, nuevo_estado, ruta_nueva or error.
    """
    try:
        # Only confirmed analyses should be applied; if it's already applied, return success
        if analisis.estado == 'aplicado':
            return {'ok': True, 'mensaje': 'Análisis ya aplicado', 'nuevo_estado': 'aplicado'}

        # If not confirmed, still allow apply when explicitly requested
        # Verify file exists
        if not os.path.exists(analisis.ruta_archivo):
            analisis.estado = 'error'
            analisis.error_mensaje = 'Archivo no encontrado en el sistema'
            analisis.save()
            return {'ok': False, 'error': 'El archivo ya no existe'}

        carpeta_archivo = os.path.dirname(analisis.ruta_archivo)
        ruta_nueva = os.path.join(carpeta_archivo, analisis.nombre_sugerido)

        # Evitar sobrescribir si el archivo ya existe
        if os.path.exists(ruta_nueva) and ruta_nueva != analisis.ruta_archivo:
            contador = 1
            nombre_base, extension = os.path.splitext(analisis.nombre_sugerido)
            while os.path.exists(os.path.join(carpeta_archivo, f"{nombre_base}_{contador}{extension}")):
                contador += 1
            ruta_nueva = os.path.join(carpeta_archivo, f"{nombre_base}_{contador}{extension}")

        # Renombrar archivo
        os.rename(analisis.ruta_archivo, ruta_nueva)

        # Actualizar análisis
        analisis.estado = 'aplicado'
        analisis.save()

        # Registrar en historial
        HistorialMovimiento.objects.create(
            nombre_archivo=analisis.nombre_sugerido,
            extension=os.path.splitext(analisis.nombre_sugerido)[1],
            ruta_origen=analisis.ruta_archivo,
            ruta_destino=ruta_nueva,
            exitoso=True,
            renombrado_por_ia=True,
            nombre_original=analisis.nombre_actual,
            razon_renombrado=analisis.razon_analisis
        )

        return {
            'ok': True,
            'mensaje': f"✅ Archivo renombrado correctamente:\n{analisis.nombre_actual} → {analisis.nombre_sugerido}",
            'nuevo_estado': 'aplicado',
            'ruta_nueva': ruta_nueva
        }

    except Exception as e:
        analisis.estado = 'error'
        analisis.error_mensaje = str(e)
        analisis.save()
        return {'ok': False, 'error': f'Error al renombrar archivo: {str(e)}'}
