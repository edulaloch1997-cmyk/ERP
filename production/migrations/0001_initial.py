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
            name='BOM',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('code', models.CharField(max_length=30, unique=True, verbose_name='Código BOM')),
                ('base_qty', models.DecimalField(decimal_places=3, default=1, max_digits=14, verbose_name='Cantidad base')),
                ('version', models.CharField(default='1', max_length=20, verbose_name='Versión')),
                ('valid_from', models.DateField(default=django.utils.timezone.localdate, verbose_name='Válido desde')),
                ('valid_to', models.DateField(blank=True, null=True, verbose_name='Válido hasta')),
                ('yield_pct', models.DecimalField(decimal_places=2, default=100, max_digits=5, verbose_name='Rendimiento (%)')),
                ('notes', models.TextField(blank=True, verbose_name='Notas')),
                ('active', models.BooleanField(default=True, verbose_name='Activo')),
                ('product', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='boms', to='catalog.product', verbose_name='Producto terminado')),
                ('base_unit', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='catalog.unit', verbose_name='UoM base')),
            ],
            options={'ordering': ['product__internal_code', 'version'], 'verbose_name': 'lista de materiales (BOM)', 'verbose_name_plural': 'listas de materiales (BOM)'},
        ),
        migrations.CreateModel(
            name='BOMLine',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('item_number', models.PositiveIntegerField(default=10, verbose_name='N° posición')),
                ('quantity', models.DecimalField(decimal_places=6, max_digits=14, verbose_name='Cantidad')),
                ('scrap_pct', models.DecimalField(decimal_places=2, default=0, max_digits=5, verbose_name='Merma (%)')),
                ('item_type', models.CharField(choices=[('L', 'Material (L)'), ('T', 'Texto (T)'), ('R', 'Variable (R)')], default='L', max_length=1, verbose_name='Tipo posición')),
                ('notes', models.CharField(blank=True, max_length=200, verbose_name='Texto posición')),
                ('bom', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='lines', to='production.bom')),
                ('component', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='catalog.product', verbose_name='Componente')),
                ('unit', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='catalog.unit', verbose_name='UoM')),
                ('storage', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to='warehouses.storage', verbose_name='Almacén emisor')),
            ],
            options={'ordering': ['item_number'], 'unique_together': {('bom', 'item_number')}},
        ),
        migrations.CreateModel(
            name='ProductionOrder',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('number', models.CharField(blank=True, max_length=20, unique=True, verbose_name='N° Orden')),
                ('target_qty', models.DecimalField(decimal_places=3, max_digits=14, verbose_name='Cantidad planificada')),
                ('produced_qty', models.DecimalField(decimal_places=3, default=0, max_digits=14, verbose_name='Cantidad producida')),
                ('planned_start', models.DateField(default=django.utils.timezone.localdate, verbose_name='Fecha inicio planificada')),
                ('planned_end', models.DateField(default=django.utils.timezone.localdate, verbose_name='Fecha fin planificada')),
                ('actual_start', models.DateField(blank=True, null=True, verbose_name='Fecha inicio real')),
                ('actual_end', models.DateField(blank=True, null=True, verbose_name='Fecha fin real')),
                ('status', models.CharField(choices=[('CREATED','Creada'),('RELEASED','Liberada'),('PARTIAL','Confirmación parcial'),('CONFIRMED','Confirmada'),('CLOSED','Cerrada'),('CANCELLED','Anulada')], default='CREATED', max_length=12, verbose_name='Estado')),
                ('notes', models.TextField(blank=True, verbose_name='Notas')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('bom', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='production.bom', verbose_name='BOM / Receta')),
                ('product', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='catalog.product', verbose_name='Producto a fabricar')),
                ('unit', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='catalog.unit', verbose_name='UoM')),
                ('warehouse', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='warehouses.warehouse', verbose_name='Centro producción')),
                ('storage_pt', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='prod_orders_pt', to='warehouses.storage', verbose_name='Almacén entrada PT')),
                ('location_pt', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='prod_orders_pt', to='warehouses.location', verbose_name='Ubicación entrada PT')),
                ('created_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='production_orders_created', to=settings.AUTH_USER_MODEL)),
            ],
            options={'ordering': ['-created_at'], 'verbose_name': 'orden de fabricación', 'verbose_name_plural': 'órdenes de fabricación'},
        ),
        migrations.CreateModel(
            name='ProductionOrderComponent',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('qty_planned', models.DecimalField(decimal_places=6, max_digits=14, verbose_name='Cant. planificada')),
                ('qty_issued', models.DecimalField(decimal_places=6, default=0, max_digits=14, verbose_name='Cant. consumida')),
                ('order', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='components', to='production.productionorder')),
                ('component', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='catalog.product')),
                ('unit', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='catalog.unit')),
                ('storage', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to='warehouses.storage')),
                ('lot', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to='inventory.lot')),
            ],
        ),
        migrations.CreateModel(
            name='ProductionConfirmation',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('confirmation_date', models.DateField(default=django.utils.timezone.localdate)),
                ('notes', models.TextField(blank=True)),
                ('posted', models.BooleanField(default=False)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('order', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='confirmations', to='production.productionorder')),
                ('created_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to=settings.AUTH_USER_MODEL)),
            ],
            options={'ordering': ['-created_at']},
        ),
        migrations.CreateModel(
            name='ProductionConfirmationLine',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('quantity', models.DecimalField(decimal_places=6, max_digits=14)),
                ('confirmation', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='lines', to='production.productionconfirmation')),
                ('component', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='catalog.product')),
                ('lot', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='inventory.lot')),
                ('warehouse', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='warehouses.warehouse')),
                ('storage', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='warehouses.storage')),
                ('location', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='warehouses.location')),
                ('unit', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='catalog.unit')),
            ],
        ),
    ]
