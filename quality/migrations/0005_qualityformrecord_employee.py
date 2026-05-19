import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('quality', '0004_qualityformrecord_warehouse_evidence'),
        ('personnel', '0001_initial'),
    ]
    operations = [
        migrations.AddField(
            model_name='qualityformrecord',
            name='employee',
            field=models.ForeignKey(
                blank=True, null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='quality_records',
                to='personnel.employee',
                verbose_name='Empleado inspeccionado',
            ),
        ),
    ]
