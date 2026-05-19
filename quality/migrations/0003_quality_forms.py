import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('quality', '0002_haccp'),
        ('inventory', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.CreateModel(
            name='QualityFormType',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('code', models.CharField(max_length=20, unique=True, verbose_name='Código')),
                ('name', models.CharField(max_length=150, verbose_name='Nombre del formulario')),
                ('category', models.CharField(choices=[('HACCP','HACCP / PCC'),('HYGIENE','Higiene personal'),('CLEAN','Limpieza y sanitización'),('VEHICLE','Vehículos'),('TEMP','Control de temperatura'),('PRODUCT','Calidad de producto'),('OTHER','Otro')], default='OTHER', max_length=10, verbose_name='Categoría')),
                ('frequency', models.CharField(choices=[('3xDIA','3 veces por día'),('2xDIA','2 veces por día'),('DIARIO','Diario'),('SEMANAL','Semanal'),('MENSUAL','Mensual')], default='DIARIO', max_length=10, verbose_name='Frecuencia de llenado')),
                ('description', models.TextField(blank=True, verbose_name='Descripción / instrucciones')),
                ('requires_validation', models.BooleanField(default=True, verbose_name='Requiere validación')),
                ('validator_role', models.CharField(blank=True, max_length=80, verbose_name='Rol del validador')),
                ('active', models.BooleanField(default=True, verbose_name='Activo')),
            ],
            options={'ordering': ['category', 'name'], 'verbose_name': 'tipo de formulario de calidad'},
        ),
        migrations.CreateModel(
            name='QualityFormField',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('order', models.PositiveIntegerField(default=10, verbose_name='Orden')),
                ('label', models.CharField(max_length=100, verbose_name='Etiqueta')),
                ('field_type', models.CharField(choices=[('TEXT','Texto libre'),('NUMBER','Número'),('YESNO','Sí / No'),('SELECT','Selección'),('TEMP','Temperatura (°C)'),('TIME','Hora')], default='TEXT', max_length=10, verbose_name='Tipo')),
                ('options', models.CharField(blank=True, max_length=300, verbose_name='Opciones (separadas por |)')),
                ('required', models.BooleanField(default=True, verbose_name='Obligatorio')),
                ('min_value', models.DecimalField(blank=True, decimal_places=2, max_digits=8, null=True, verbose_name='Valor mínimo')),
                ('max_value', models.DecimalField(blank=True, decimal_places=2, max_digits=8, null=True, verbose_name='Valor máximo')),
                ('form_type', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='fields', to='quality.qualityformtype')),
            ],
            options={'ordering': ['form_type', 'order']},
        ),
        migrations.CreateModel(
            name='QualityFormRecord',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('record_date', models.DateField(default=django.utils.timezone.localdate, verbose_name='Fecha')),
                ('record_time', models.TimeField(blank=True, null=True, verbose_name='Hora')),
                ('shift', models.CharField(blank=True, max_length=20, verbose_name='Turno')),
                ('status', models.CharField(choices=[('DRAFT','Borrador'),('PENDING','Pendiente de validación'),('APPROVED','Aprobado'),('REJECTED','Rechazado — requiere corrección')], default='PENDING', max_length=10, verbose_name='Estado')),
                ('notes', models.TextField(blank=True, verbose_name='Observaciones generales')),
                ('validated_at', models.DateTimeField(blank=True, null=True, verbose_name='Fecha validación')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('form_type', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='records', to='quality.qualityformtype', verbose_name='Tipo de formulario')),
                ('filled_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='quality_records_filled', to=settings.AUTH_USER_MODEL, verbose_name='Llenado por')),
                ('validated_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='quality_records_validated', to=settings.AUTH_USER_MODEL, verbose_name='Validado por')),
                ('lot', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='inventory.lot', verbose_name='Lote relacionado')),
                ('ccp', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='quality.criticalcontrolpoint', verbose_name='PCC relacionado')),
            ],
            options={'ordering': ['-record_date', '-record_time', '-created_at']},
        ),
        migrations.CreateModel(
            name='QualityFormAnswer',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('value_text', models.CharField(blank=True, max_length=500, verbose_name='Valor texto')),
                ('value_number', models.DecimalField(blank=True, decimal_places=3, max_digits=10, null=True, verbose_name='Valor numérico')),
                ('is_out_of_range', models.BooleanField(default=False, verbose_name='Fuera de rango')),
                ('record', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='answers', to='quality.qualityformrecord')),
                ('field', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='quality.qualityformfield')),
            ],
            options={'unique_together': {('record', 'field')}},
        ),
    ]
