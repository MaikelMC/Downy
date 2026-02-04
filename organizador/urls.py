from django.urls import path
from . import views

app_name = 'organizador'

urlpatterns = [
    # Dashboard principal
    path('', views.dashboard, name='dashboard'),
    
    # Configuración
    path('configuracion/', views.configuracion, name='configuracion'),
    
    # Configuración de IA
    path('configurar-ia/', views.configurar_ia, name='configurar_ia'),
    
    # Dashboard de IA (renombrado inteligente)
    path('dashboard-ia/', views.dashboard_ia, name='dashboard_ia'),
    
    # Categorías
    path('categorias/', views.categorias, name='categorias'),
    path('categorias/crear/', views.categoria_crear, name='categoria_crear'),
    path('categorias/<int:pk>/editar/', views.categoria_editar, name='categoria_editar'),
    path('categorias/<int:pk>/eliminar/', views.categoria_eliminar, name='categoria_eliminar'),
    
    # Historial
    path('historial/', views.historial, name='historial'),
    
    # Acerca de Kinary
    path('acerca/', views.acerca, name='acerca'),
    
    # API para control del monitor
    path('api/monitor/iniciar/', views.api_monitor_iniciar, name='api_monitor_iniciar'),
    path('api/monitor/detener/', views.api_monitor_detener, name='api_monitor_detener'),
    path('api/monitor/estado/', views.api_monitor_estado, name='api_monitor_estado'),
    path('api/ordenar/', views.api_ordenar_carpeta, name='api_ordenar_carpeta'),
    # API seleccionar carpeta
    path('api/seleccionar-carpeta/', views.api_seleccionar_carpeta, name='api_seleccionar_carpeta'),
    # API toggle categoría
    path('api/categoria/<int:pk>/toggle/', views.api_categoria_toggle, name='api_categoria_toggle'),
    
    # API para análisis de IA
    path('api/analisis-ia/listar/', views.api_analisis_ia_listar, name='api_analisis_ia_listar'),
    path('api/analisis-ia/confirmar/', views.api_analisis_ia_confirmar, name='api_analisis_ia_confirmar'),
    path('api/analisis-ia/rechazar/', views.api_analisis_ia_rechazar, name='api_analisis_ia_rechazar'),
    path('api/analisis-ia/aplicar/', views.api_analisis_ia_aplicar, name='api_analisis_ia_aplicar'),
    path('api/analisis-ia/analizar-carpeta/', views.api_analisis_ia_analizar_carpeta, name='api_analisis_ia_analizar_carpeta'),
]
