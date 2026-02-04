# Generated migration for AnalisisIA model

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('organizador', '0002_agregar_soporte_ia'),
    ]

    operations = [
        migrations.CreateModel(
            name='AnalisisIA',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('ruta_archivo', models.CharField(help_text='Ruta completa del archivo a analizar', max_length=500, verbose_name='Ruta del archivo')),
                ('nombre_actual', models.CharField(max_length=255, verbose_name='Nombre actual')),
                ('nombre_sugerido', models.CharField(max_length=255, verbose_name='Nombre sugerido por IA')),
                ('razon_analisis', models.TextField(help_text='Explicación de por qué la IA sugiere este nombre', verbose_name='Razón del análisis')),
                ('contenido_resumido', models.TextField(blank=True, help_text='Primeros caracteres del contenido analizado', null=True, verbose_name='Contenido resumido')),
                ('estado', models.CharField(choices=[('pendiente', 'Pendiente de confirmación'), ('confirmado', 'Confirmado - en cola de procesamiento'), ('aplicado', 'Renombrado aplicado'), ('rechazado', 'Rechazado por usuario'), ('error', 'Error en el análisis')], default='pendiente', max_length=20, verbose_name='Estado del análisis')),
                ('fecha_analisis', models.DateTimeField(auto_now_add=True, verbose_name='Fecha del análisis')),
                ('fecha_confirmacion', models.DateTimeField(blank=True, null=True, verbose_name='Fecha de confirmación')),
                ('confianza_ia', models.IntegerField(default=50, help_text='Confianza de la IA en el análisis (0-100)', verbose_name='Nivel de confianza')),
                ('error_mensaje', models.TextField(blank=True, null=True, verbose_name='Mensaje de error')),
            ],
            options={
                'verbose_name': 'Análisis IA',
                'verbose_name_plural': 'Análisis IA',
                'ordering': ['-fecha_analisis'],
            },
        ),
    ]
