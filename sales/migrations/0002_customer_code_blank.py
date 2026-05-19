from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('sales', '0001_initial')]
    operations = [
        migrations.AlterField(
            model_name='customer', name='code',
            field=models.CharField(blank=True, max_length=20, unique=True, verbose_name='Código'),
        ),
    ]
