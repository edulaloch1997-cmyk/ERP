import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = [
        ('catalog', '0001_initial'),
        ('warehouses', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.CreateModel(
            name='NumberSequence',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('key', models.CharField(max_length=50, unique=True)),
                ('current_value', models.PositiveBigIntegerField(default=0)),
            ],
        ),
        migrations.CreateModel(
            name='MovementType',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('code', models.CharField(max_length=5, unique=True)),
                ('name', models.CharField(max_length=120)),
                ('nature', models.CharField(choices=[('IN', 'Entrada'), ('OUT', 'Salida'), ('INT', 'Interno'), ('CTRL', 'Control')], max_length=4)),
                ('affects_stock', models.BooleanField(default=True)),
                ('active', models.BooleanField(default=True)),
                ('legend', models.CharField(blank=True, help_text='Leyenda explicativa para el usuario', max_length=255)),
                ('requires_supplier', models.BooleanField(default=False)),
                ('requires_unit_cost', models.BooleanField(default=False)),
                ('requires_invoice_number', models.BooleanField(default=False)),
                ('requires_delivery_note_number', models.BooleanField(default=False)),
                ('reverse_type', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='inventory.movementtype')),
            ],
        ),
        migrations.CreateModel(
            name='Lot',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('lot_number', models.CharField(max_length=50)),
                ('production_date', models.DateField(blank=True, null=True)),
                ('expiry_date', models.DateField(default='9999-12-31')),
                ('status', models.CharField(choices=[('AVAILABLE', 'Disponible'), ('BLOCKED', 'Bloqueado'), ('QUARANTINE', 'Cuarentena'), ('EXPIRED', 'Vencido'), ('DEPLETED', 'Agotado')], default='AVAILABLE', max_length=20)),
                ('notes', models.TextField(blank=True)),
                ('product', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='lots', to='catalog.product')),
                ('supplier', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to='catalog.supplier')),
            ],
            options={'unique_together': {('product', 'lot_number')}},
        ),
        migrations.CreateModel(
            name='StockBalance',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('quantity', models.DecimalField(decimal_places=3, default=0, max_digits=14)),
                ('unit_cost', models.DecimalField(decimal_places=4, default=0, max_digits=14)),
                ('blocked_for_count', models.BooleanField(default=False)),
                ('product', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='catalog.product')),
                ('lot', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='inventory.lot')),
                ('warehouse', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='warehouses.warehouse')),
                ('storage', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='warehouses.storage')),
                ('location', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='warehouses.location')),
            ],
            options={'unique_together': {('product', 'lot', 'warehouse', 'storage', 'location')}},
        ),
        migrations.CreateModel(
            name='InventoryMovement',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('material_document_number', models.CharField(blank=True, max_length=20, unique=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('posting_date', models.DateField(default=django.utils.timezone.localdate, help_text='Fecha contable')),
                ('document_date', models.DateField(default=django.utils.timezone.localdate, help_text='Fecha del documento')),
                ('quantity', models.DecimalField(decimal_places=3, max_digits=14)),
                ('unit_cost', models.DecimalField(decimal_places=4, default=0, max_digits=14)),
                ('total_cost', models.DecimalField(decimal_places=4, default=0, max_digits=16)),
                ('reference', models.CharField(blank=True, max_length=100)),
                ('invoice_number', models.CharField(blank=True, max_length=60)),
                ('invoice_file', models.FileField(blank=True, null=True, upload_to='inventory/invoices/')),
                ('delivery_note_number', models.CharField(blank=True, max_length=60)),
                ('delivery_note_file', models.FileField(blank=True, null=True, upload_to='inventory/delivery_notes/')),
                ('notes', models.TextField(blank=True)),
                ('movement_type', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='inventory.movementtype')),
                ('product', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='catalog.product')),
                ('lot', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='inventory.lot')),
                ('supplier', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to='catalog.supplier')),
                ('warehouse_from', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='movements_from_wh', to='warehouses.warehouse')),
                ('storage_from', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='movements_from_storage', to='warehouses.storage')),
                ('location_from', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='movements_from_loc', to='warehouses.location')),
                ('warehouse_to', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='movements_to_wh', to='warehouses.warehouse')),
                ('storage_to', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='movements_to_storage', to='warehouses.storage')),
                ('location_to', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='movements_to_loc', to='warehouses.location')),
                ('created_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to=settings.AUTH_USER_MODEL)),
                ('related_movement', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='inventory.inventorymovement')),
            ],
            options={'ordering': ['-created_at', '-id']},
        ),
        migrations.CreateModel(
            name='InventoryDocument',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('number', models.CharField(max_length=30, unique=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('posting_date', models.DateField(default=django.utils.timezone.localdate)),
                ('status', models.CharField(choices=[('OPEN', 'Abierto'), ('COUNTED', 'Contado'), ('RECOUNT', 'Reconteo'), ('POSTED', 'Contabilizado')], default='OPEN', max_length=10)),
                ('notes', models.TextField(blank=True)),
                ('warehouse', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='warehouses.warehouse')),
                ('created_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.CreateModel(
            name='InventoryDocumentLine',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('counted_quantity', models.DecimalField(blank=True, decimal_places=3, max_digits=14, null=True)),
                ('recount_quantity', models.DecimalField(blank=True, decimal_places=3, max_digits=14, null=True)),
                ('posted', models.BooleanField(default=False)),
                ('document', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='lines', to='inventory.inventorydocument')),
                ('stock_balance', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='inventory.stockbalance')),
            ],
        ),
    ]
