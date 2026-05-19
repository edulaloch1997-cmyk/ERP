from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('catalog', '0002_unitconversion_materialsubstitute'),
    ]
    operations = [
        migrations.AlterField(
            model_name='product',
            name='internal_code',
            field=models.CharField(
                blank=True, max_length=30, unique=True,
                verbose_name='Código material'
            ),
        ),
    ]
