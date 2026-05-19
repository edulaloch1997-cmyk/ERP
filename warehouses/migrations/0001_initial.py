from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [
        migrations.CreateModel(
            name='Warehouse',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('code', models.CharField(max_length=20, unique=True)),
                ('name', models.CharField(max_length=120)),
                ('management_type', models.CharField(choices=[('IM', 'IM'), ('WMS', 'WMS')], default='IM', max_length=3)),
                ('active', models.BooleanField(default=True)),
            ],
        ),
        migrations.CreateModel(
            name='Storage',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('code', models.CharField(max_length=20)),
                ('name', models.CharField(max_length=120)),
                ('is_production', models.BooleanField(default=False)),
                ('is_reception', models.BooleanField(default=False)),
                ('is_dispatch', models.BooleanField(default=False)),
                ('is_quarantine', models.BooleanField(default=False)),
                ('active', models.BooleanField(default=True)),
                ('warehouse', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='storages', to='warehouses.warehouse')),
            ],
            options={'unique_together': {('warehouse', 'code')}},
        ),
        migrations.CreateModel(
            name='Location',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('code', models.CharField(max_length=40)),
                ('aisle', models.CharField(blank=True, max_length=20)),
                ('level', models.CharField(blank=True, max_length=20)),
                ('position', models.CharField(blank=True, max_length=20)),
                ('is_generic', models.BooleanField(default=False)),
                ('active', models.BooleanField(default=True)),
                ('storage', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='locations', to='warehouses.storage')),
            ],
            options={'unique_together': {('storage', 'code')}},
        ),
    ]
