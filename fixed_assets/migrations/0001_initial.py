import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = [
        ('catalog', '0001_initial'),
        ('warehouses', '0001_initial'),
    ]
    operations = [
        migrations.CreateModel(
            name='FixedAsset',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('code', models.CharField(max_length=30, unique=True, verbose_name='Código activo')),
                ('name', models.CharField(max_length=150, verbose_name='Nombre activo')),
                ('description', models.TextField(blank=True, verbose_name='Descripción')),
                ('brand', models.CharField(blank=True, max_length=80, verbose_name='Marca')),
                ('model', models.CharField(blank=True, max_length=80, verbose_name='Modelo')),
                ('serial_number', models.CharField(blank=True, max_length=80, verbose_name='Número de serie')),
                ('plate', models.CharField(blank=True, max_length=20, verbose_name='Patente')),
                ('purchase_date', models.DateField(blank=True, null=True, verbose_name='Fecha compra')),
                ('start_use_date', models.DateField(blank=True, null=True, verbose_name='Fecha puesta en marcha')),
                ('purchase_value', models.DecimalField(decimal_places=2, default=0, max_digits=16, verbose_name='Valor compra')),
                ('useful_life_years', models.PositiveIntegerField(default=0, verbose_name='Vida útil (años)')),
                ('residual_value', models.DecimalField(decimal_places=2, default=0, max_digits=16, verbose_name='Valor residual')),
                ('current_value', models.DecimalField(decimal_places=2, default=0, max_digits=16, verbose_name='Valor actual')),
                ('status', models.CharField(choices=[('ACTIVE', 'Activo'), ('MAINTENANCE', 'En mantención'), ('INACTIVE', 'Inactivo'), ('DISPOSED', 'Dado de baja')], default='ACTIVE', max_length=20, verbose_name='Estado')),
                ('active', models.BooleanField(default=True, verbose_name='Activo')),
                ('asset_type', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='catalog.assettype', verbose_name='Tipo de activo')),
                ('supplier', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to='catalog.supplier', verbose_name='Proveedor')),
                ('warehouse', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to='warehouses.warehouse', verbose_name='Bodega')),
            ],
            options={'ordering': ['code']},
        ),
    ]
