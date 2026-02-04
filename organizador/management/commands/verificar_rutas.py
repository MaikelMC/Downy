"""
Django management command para verificar y migrar rutas de usuario.
Útil cuando la aplicación se instala en una nueva PC.
"""

from django.core.management.base import BaseCommand
from organizador.path_migrator import verificar_y_migrar_configuracion, PathMigrator
from organizador.models import Configuracion, CategoriaArchivo


class Command(BaseCommand):
    help = 'Verifica y migra las rutas de carpetas al usuario actual'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--force',
            action='store_true',
            help='Fuerza la migración de todas las rutas al usuario actual',
        )
        parser.add_argument(
            '--check',
            action='store_true', 
            help='Solo verifica las rutas sin modificar nada',
        )
    
    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('\n🔧 Verificador de Rutas - Kinary'))
        self.stdout.write('=' * 50)
        
        migrator = PathMigrator()
        
        # Mostrar información del sistema
        self.stdout.write(f"\n📍 Usuario actual: {migrator.current_username}")
        self.stdout.write(f"📁 Carpeta home: {migrator.user_home}")
        self.stdout.write(f"💻 Sistema: {migrator.os_type}\n")
        
        if options['check']:
            self._verificar_rutas(migrator)
        elif options['force']:
            self._forzar_migracion(migrator)
        else:
            # Ejecutar verificación y migración normal
            cambios = verificar_y_migrar_configuracion()
            
            if cambios == 0:
                self.stdout.write(self.style.SUCCESS('\n✅ No se requieren cambios.'))
            else:
                self.stdout.write(self.style.SUCCESS(f'\n✅ Se aplicaron {cambios} cambio(s).'))
    
    def _verificar_rutas(self, migrator):
        """Solo verifica las rutas sin modificar."""
        self.stdout.write(self.style.WARNING('🔍 Modo verificación (sin cambios)\n'))
        
        problemas = 0
        
        # Verificar configuración
        try:
            config = Configuracion.get_configuracion()
            if migrator.necesita_migracion(config.carpeta_origen):
                self.stdout.write(self.style.ERROR(
                    f'  ❌ Carpeta de origen necesita migración:'
                ))
                self.stdout.write(f'     Actual: {config.carpeta_origen}')
                self.stdout.write(f'     Nueva:  {migrator.migrar_ruta(config.carpeta_origen)}')
                problemas += 1
            else:
                self.stdout.write(self.style.SUCCESS(
                    f'  ✓ Carpeta de origen OK: {config.carpeta_origen}'
                ))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'  ❌ Error: {e}'))
            problemas += 1
        
        # Verificar categorías
        self.stdout.write('\n📁 Categorías:')
        for categoria in CategoriaArchivo.objects.all():
            if migrator.necesita_migracion(categoria.carpeta_destino):
                self.stdout.write(self.style.ERROR(
                    f'  ❌ {categoria.icono} {categoria.nombre} necesita migración'
                ))
                self.stdout.write(f'     Actual: {categoria.carpeta_destino}')
                self.stdout.write(f'     Nueva:  {migrator.migrar_ruta(categoria.carpeta_destino)}')
                problemas += 1
            else:
                self.stdout.write(self.style.SUCCESS(
                    f'  ✓ {categoria.icono} {categoria.nombre}: OK'
                ))
        
        if problemas > 0:
            self.stdout.write(self.style.WARNING(
                f'\n⚠ Se encontraron {problemas} ruta(s) que necesitan migración.'
            ))
            self.stdout.write('   Ejecute: python manage.py verificar_rutas (sin --check)')
        else:
            self.stdout.write(self.style.SUCCESS('\n✅ Todas las rutas están correctas.'))
    
    def _forzar_migracion(self, migrator):
        """Fuerza la migración de todas las rutas."""
        self.stdout.write(self.style.WARNING('⚡ Modo forzado - Migrando todas las rutas\n'))
        
        cambios = 0
        
        # Migrar configuración
        try:
            config = Configuracion.get_configuracion()
            ruta_anterior = config.carpeta_origen
            config.carpeta_origen = migrator.migrar_ruta(config.carpeta_origen)
            config.save()
            self.stdout.write(self.style.SUCCESS('  ✅ Carpeta de origen actualizada:'))
            self.stdout.write(f'     Antes: {ruta_anterior}')
            self.stdout.write(f'     Ahora: {config.carpeta_origen}')
            cambios += 1
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'  ❌ Error: {e}'))
        
        # Migrar todas las categorías
        self.stdout.write('\n📁 Categorías:')
        for categoria in CategoriaArchivo.objects.all():
            ruta_anterior = categoria.carpeta_destino
            categoria.carpeta_destino = migrator.migrar_ruta(categoria.carpeta_destino)
            categoria.save()
            self.stdout.write(self.style.SUCCESS(
                f'  ✅ {categoria.icono} {categoria.nombre}:'
            ))
            self.stdout.write(f'     Antes: {ruta_anterior}')
            self.stdout.write(f'     Ahora: {categoria.carpeta_destino}')
            cambios += 1
        
        self.stdout.write(self.style.SUCCESS(f'\n✅ Se migraron {cambios} ruta(s).'))
