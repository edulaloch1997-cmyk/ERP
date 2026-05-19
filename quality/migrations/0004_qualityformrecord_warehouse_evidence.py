import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('quality', '0003_quality_forms'),
        ('warehouses', '0001_initial'),
    ]
    operations = [
        migrations.AddField(
            model_name='qualityformrecord',
            name='warehouse',
            field=models.ForeignKey(
                blank=True, null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                to='warehouses.warehouse',
                verbose_name='Bodega / Centro',
            ),
        ),
        migrations.AddField(
            model_name='qualityformrecord',
            name='evidence',
            field=models.FileField(
                blank=True, null=True,
                upload_to='quality/evidence/',
                verbose_name='Evidencia (imagen o PDF)',
            ),
        ),
    ]
