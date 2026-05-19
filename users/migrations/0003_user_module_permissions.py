from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('users', '0002_user_allowed_movement_types'),
    ]
    operations = [
        migrations.AddField(
            model_name='user',
            name='is_quality_validator',
            field=models.BooleanField(
                default=False,
                help_text='Puede aprobar/rechazar registros de calidad',
                verbose_name='Validador de calidad',
            ),
        ),
        migrations.AddField(
            model_name='user',
            name='allowed_modules',
            field=models.JSONField(
                blank=True,
                default=list,
                help_text='Lista de módulos habilitados. Vacío = todos.',
                verbose_name='Módulos con acceso',
            ),
        ),
    ]
