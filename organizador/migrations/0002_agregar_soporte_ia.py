"""
Migración: Agregar campos de soporte para renombrado inteligente por IA
"""

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('organizador', '0001_initial'),
    ]

    operations = [
        # Agregar campos a Configuracion
        migrations.AddField(
            model_name='configuracion',
            name='renombrado_ia_activo',
            field=models.BooleanField(
                default=False,
                verbose_name='Renombrado inteligente (IA)',
                help_text='Activa el renombrado automático de documentos basado en IA'
            ),
        ),
        migrations.AddField(
            model_name='configuracion',
            name='api_key_mistral',
            field=models.CharField(
                max_length=500,
                blank=True,
                null=True,
                verbose_name='API Key de Mistral AI',
                help_text='Clave API para usar el servicio de Mistral AI'
            ),
        ),
        
        # Agregar campos a HistorialMovimiento
        migrations.AddField(
            model_name='historialmovimiento',
            name='renombrado_por_ia',
            field=models.BooleanField(
                default=False,
                verbose_name='Renombrado por IA',
                help_text='Indica si el archivo fue renombrado por el motor de IA'
            ),
        ),
        migrations.AddField(
            model_name='historialmovimiento',
            name='nombre_original',
            field=models.CharField(
                max_length=255,
                blank=True,
                null=True,
                verbose_name='Nombre original del archivo',
                help_text='Nombre que tenía el archivo antes del renombrado por IA'
            ),
        ),
        migrations.AddField(
            model_name='historialmovimiento',
            name='razon_renombrado',
            field=models.TextField(
                blank=True,
                null=True,
                verbose_name='Razón del renombrado',
                help_text='Explicación de por qué se renombró el archivo'
            ),
        ),
    ]
