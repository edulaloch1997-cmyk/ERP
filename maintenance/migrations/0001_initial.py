import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = [
        ('fixed_assets', '0001_initial'),
    ]
    operations = [
        migrations.CreateModel(
            name='MaintenancePlan',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('name', models.CharField(max_length=120)),
                ('frequency', models.CharField(choices=[('ANUAL', 'Anual'), ('SEM', 'Semestral'), ('TRI', 'Trimestral'), ('MEN', 'Mensual')], default='ANUAL', max_length=10)),
                ('start_date', models.DateField(default='2024-01-01', verbose_name='Fecha inicio plan')),
                ('annual_budget', models.DecimalField(decimal_places=2, default=0, max_digits=16)),
                ('checklist_required', models.BooleanField(default=True)),
                ('active', models.BooleanField(default=True)),
                ('asset', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='maintenance_plans', to='fixed_assets.fixedasset')),
            ],
        ),
        migrations.CreateModel(
            name='MaintenanceWorkOrder',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('code', models.CharField(max_length=30, unique=True)),
                ('scheduled_date', models.DateField(blank=True, null=True)),
                ('executed_date', models.DateField(blank=True, null=True)),
                ('status', models.CharField(choices=[('OPEN', 'Abierta'), ('PLAN', 'Planificada'), ('EXEC', 'En ejecución'), ('DONE', 'Cerrada')], default='OPEN', max_length=10)),
                ('estimated_cost', models.DecimalField(decimal_places=2, default=0, max_digits=16)),
                ('real_cost', models.DecimalField(decimal_places=2, default=0, max_digits=16)),
                ('description', models.TextField(blank=True)),
                ('checklist_text', models.TextField(blank=True)),
                ('asset', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='work_orders', to='fixed_assets.fixedasset')),
                ('plan', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='work_orders', to='maintenance.maintenanceplan')),
            ],
        ),
        migrations.CreateModel(
            name='MaintenanceAttachment',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('file', models.FileField(upload_to='maintenance/')),
                ('name', models.CharField(max_length=150)),
                ('uploaded_at', models.DateTimeField(auto_now_add=True)),
                ('work_order', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='attachments', to='maintenance.maintenanceworkorder')),
            ],
        ),
    ]
