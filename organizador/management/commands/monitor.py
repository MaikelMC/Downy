"""
Django management command para ejecutar el monitor de descargas.
"""

import signal
import sys
from django.core.management.base import BaseCommand
from organizador.services import monitor_service


class Command(BaseCommand):
    help = 'Inicia el monitor de la carpeta de descargas'

    def add_arguments(self, parser):
        parser.add_argument(
            '--carpeta',
            type=str,
            help='Ruta de la carpeta a monitorear (opcional)',
        )

    def handle(self, *args, **options):
        carpeta = options.get('carpeta')
        
        # Configurar señales para detener el monitor gracefully
        def signal_handler(signum, frame):
            self.stdout.write(self.style.WARNING('\n⏹ Deteniendo monitor...'))
            monitor_service.detener()
            sys.exit(0)
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        self.stdout.write(self.style.SUCCESS('🚀 Iniciando monitor de descargas...'))
        
        if monitor_service.iniciar(carpeta):
            self.stdout.write(self.style.SUCCESS(
                f'✅ Monitor activo en: {monitor_service.carpeta_monitoreada}'
            ))
            self.stdout.write(self.style.WARNING('Presiona Ctrl+C para detener'))
            
            # Mantener el proceso corriendo
            try:
                while monitor_service.activo:
                    signal.pause() if hasattr(signal, 'pause') else __import__('time').sleep(1)
            except KeyboardInterrupt:
                pass
        else:
            self.stdout.write(self.style.ERROR('❌ Error iniciando el monitor'))
