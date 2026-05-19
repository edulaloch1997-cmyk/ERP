import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = [
        ('catalog', '0001_initial'),
        ('inventory', '0001_initial'),
        ('warehouses', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.CreateModel(
            name='Transfer',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('number', models.CharField(max_length=30, unique=True, verbose_name='N° Traslado')),
                ('requested_date', models.DateField(default=django.utils.timezone.localdate, verbose_name='Fecha solicitud')),
                ('notes', models.TextField(blank=True, verbose_name='Observaciones')),
                ('status', models.CharField(
                    choices=[('DRAFT','Borrador'),('DISPATCHED','Despachado'),
                             ('PARTIAL','Recepción parcial'),('RECEIVED','Recibido'),('CANCELLED','Anulado')],
                    default='DRAFT', max_length=12, verbose_name='Estado')),
                ('dispatched_at', models.DateTimeField(blank=True, null=True)),
                ('received_at', models.DateTimeField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('warehouse_from', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='transfers_out', to='warehouses.warehouse', verbose_name='Bodega origen')),
                ('warehouse_to', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='transfers_in', to='warehouses.warehouse', verbose_name='Bodega destino')),
                ('created_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='transfers_created', to=settings.AUTH_USER_MODEL)),
                ('dispatched_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='transfers_dispatched', to=settings.AUTH_USER_MODEL)),
                ('received_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='transfers_received', to=settings.AUTH_USER_MODEL)),
            ],
            options={'ordering': ['-created_at'], 'verbose_name': 'traslado'},
        ),
        migrations.CreateModel(
            name='TransferLine',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('quantity_requested', models.DecimalField(decimal_places=3, max_digits=14, verbose_name='Cant. solicitada')),
                ('quantity_dispatched', models.DecimalField(decimal_places=3, default=0, max_digits=14, verbose_name='Cant. despachada')),
                ('quantity_received', models.DecimalField(decimal_places=3, default=0, max_digits=14, verbose_name='Cant. recibida')),
                ('unit_cost', models.DecimalField(decimal_places=4, default=0, max_digits=14, verbose_name='Costo unit.')),
                ('transfer', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='lines', to='transfers.transfer')),
                ('product', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='catalog.product', verbose_name='Producto')),
                ('lot', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='inventory.lot', verbose_name='Lote')),
                ('storage_from', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='transfer_lines_from', to='warehouses.storage', verbose_name='Almacén origen')),
                ('location_from', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='transfer_lines_from_loc', to='warehouses.location', verbose_name='Ubicación origen')),
                ('storage_to', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='transfer_lines_to', to='warehouses.storage', verbose_name='Almacén destino')),
                ('location_to', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='transfer_lines_to_loc', to='warehouses.location', verbose_name='Ubicación destino')),
            ],
            options={'verbose_name': 'posición de traslado'},
        ),
    ]
