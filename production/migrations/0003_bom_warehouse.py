import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('production', '0002_bomline_line_role'),
        ('warehouses', '0001_initial'),
    ]
    operations = [
        migrations.AddField(
            model_name='bom',
            name='warehouse',
            field=models.ForeignKey(
                blank=True, null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                to='warehouses.warehouse',
                verbose_name='Bodega de producción',
                help_text='Bodega donde se fabricará este producto',
            ),
        ),
    ]
