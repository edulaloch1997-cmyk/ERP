import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('maintenance', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        # MaintenancePlan new fields
        migrations.AddField('maintenanceplan', 'description',
            models.TextField(blank=True, default='', verbose_name='Descripción / alcance')),
        migrations.AddField('maintenanceplan', 'end_date',
            models.DateField(null=True, blank=True, verbose_name='Fecha fin plan')),
        migrations.AddField('maintenanceplan', 'annual_budget',
            models.DecimalField(default=0, max_digits=16, decimal_places=2, verbose_name='Presupuesto anual')),
        migrations.AddField('maintenanceplan', 'checklist_required',
            models.BooleanField(default=True, verbose_name='Requiere checklist')),
        migrations.AddField('maintenanceplan', 'checklist_template',
            models.TextField(blank=True, default='', verbose_name='Plantilla de checklist')),
        migrations.AddField('maintenanceplan', 'status',
            models.CharField(
                choices=[('ACTIVE','Activo'),('PAUSED','Pausado'),('CLOSED','Cerrado')],
                default='ACTIVE', max_length=10, verbose_name='Estado')),
        migrations.AddField('maintenanceplan', 'active',
            models.BooleanField(default=True, verbose_name='Activo')),
        migrations.AlterField('maintenanceplan', 'frequency',
            models.CharField(
                choices=[('DIA','Diario'),('SEM2','Quincenal'),('MEN','Mensual'),
                         ('MEN2','Bimestral'),('TRI','Trimestral'),('SEM','Semestral'),
                         ('ANUAL','Anual')],
                default='ANUAL', max_length=10, verbose_name='Frecuencia')),
        # MaintenanceWorkOrder new fields
        migrations.AddField('maintenanceworkorder', 'maintenance_type',
            models.CharField(
                choices=[('PLAN','Preventiva planificada'),('CORR','Correctiva'),
                         ('PRED','Predictiva'),('MEJ','Mejora / modificación'),('INSP','Inspección')],
                default='PLAN', max_length=6, verbose_name='Tipo')),
        migrations.AddField('maintenanceworkorder', 'notes',
            models.TextField(blank=True, default='', verbose_name='Notas de ejecución')),
        migrations.AddField('maintenanceworkorder', 'created_at',
            models.DateTimeField(auto_now_add=True, null=True)),
        migrations.AddField('maintenanceworkorder', 'created_by',
            models.ForeignKey(
                null=True, blank=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='work_orders_created',
                to=settings.AUTH_USER_MODEL)),
        migrations.AlterField('maintenanceworkorder', 'status',
            models.CharField(
                choices=[('PEND','Pendiente'),('PLAN','Planificada'),
                         ('EXEC','En ejecución'),('DONE','Realizada'),
                         ('SKIP','Omitida'),('CANC','Cancelada')],
                default='PEND', max_length=6, verbose_name='Estado')),
    ]
