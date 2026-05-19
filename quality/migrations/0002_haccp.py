import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('quality', '0001_initial'),
        ('inventory', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.CreateModel(
            name='HACCPProcess',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('code', models.CharField(max_length=20, unique=True, verbose_name='Código proceso')),
                ('name', models.CharField(max_length=120, verbose_name='Nombre proceso')),
                ('description', models.TextField(blank=True, verbose_name='Descripción')),
                ('active', models.BooleanField(default=True, verbose_name='Activo')),
            ],
            options={'verbose_name': 'proceso HACCP', 'verbose_name_plural': 'procesos HACCP', 'ordering': ['code']},
        ),
        migrations.CreateModel(
            name='CriticalControlPoint',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('number', models.CharField(max_length=10, verbose_name='N° PCC')),
                ('name', models.CharField(max_length=150, verbose_name='Nombre PCC')),
                ('hazard_type', models.CharField(choices=[('B', 'Biológico'), ('Q', 'Químico'), ('F', 'Físico'), ('A', 'Alérgeno')], max_length=1, verbose_name='Tipo peligro')),
                ('hazard_description', models.TextField(verbose_name='Descripción del peligro')),
                ('critical_limit', models.CharField(max_length=200, verbose_name='Límite crítico')),
                ('monitoring_procedure', models.TextField(verbose_name='Procedimiento de monitoreo')),
                ('corrective_action', models.TextField(verbose_name='Acción correctiva')),
                ('verification', models.TextField(blank=True, verbose_name='Verificación')),
                ('frequency', models.CharField(max_length=80, verbose_name='Frecuencia')),
                ('responsible', models.CharField(blank=True, max_length=100, verbose_name='Responsable')),
                ('active', models.BooleanField(default=True, verbose_name='Activo')),
                ('process', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='ccps', to='quality.haccpprocess', verbose_name='Proceso')),
            ],
            options={'verbose_name': 'punto crítico de control (PCC)', 'verbose_name_plural': 'puntos críticos de control (PCC)', 'ordering': ['process', 'number'], 'unique_together': {('process', 'number')}},
        ),
        migrations.CreateModel(
            name='HACCPRecord',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('record_date', models.DateTimeField(default=django.utils.timezone.now, verbose_name='Fecha y hora')),
                ('measured_value', models.CharField(max_length=100, verbose_name='Valor medido')),
                ('status', models.CharField(choices=[('OK', 'Dentro de límites'), ('WARN', 'Advertencia'), ('FAIL', 'Fuera de límite crítico'), ('CA', 'Acción correctiva aplicada')], max_length=4, verbose_name='Estado')),
                ('operator', models.CharField(blank=True, max_length=100, verbose_name='Operador')),
                ('corrective_action_taken', models.TextField(blank=True, verbose_name='Acción correctiva tomada')),
                ('notes', models.TextField(blank=True, verbose_name='Notas')),
                ('attachment', models.FileField(blank=True, null=True, upload_to='haccp/', verbose_name='Adjunto')),
                ('ccp', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='records', to='quality.criticalcontrolpoint', verbose_name='PCC')),
                ('lot', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='inventory.lot', verbose_name='Lote relacionado')),
                ('created_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to=settings.AUTH_USER_MODEL)),
            ],
            options={'ordering': ['-record_date'], 'verbose_name': 'registro HACCP', 'verbose_name_plural': 'registros HACCP'},
        ),
    ]
