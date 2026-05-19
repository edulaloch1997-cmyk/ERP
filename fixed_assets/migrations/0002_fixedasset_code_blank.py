from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('fixed_assets', '0001_initial'),
    ]
    operations = [
        migrations.AlterField(
            model_name='fixedasset',
            name='code',
            field=models.CharField(
                blank=True, max_length=30, unique=True,
                verbose_name='Código activo'
            ),
        ),
    ]
