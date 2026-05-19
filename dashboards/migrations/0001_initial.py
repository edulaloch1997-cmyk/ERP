from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = []
    operations = [
        migrations.CreateModel(
            name='DashboardAccess',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True)),
                ('code', models.CharField(max_length=30, unique=True)),
                ('name', models.CharField(max_length=100)),
            ],
            options={
                'verbose_name': 'Dashboard access',
                'verbose_name_plural': 'Dashboard access',
                'permissions': [
                    ('view_dashboard_portal', 'Can view dashboard portal'),
                    ('view_inventory_dashboard', 'Can view inventory dashboard'),
                    ('view_quality_dashboard', 'Can view quality dashboard'),
                    ('view_maintenance_dashboard', 'Can view maintenance dashboard'),
                ],
            },
        ),
    ]
