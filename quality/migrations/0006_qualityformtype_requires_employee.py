from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [('quality', '0005_qualityformrecord_employee')]
    operations = [
        migrations.AddField(
            model_name='qualityformtype',
            name='requires_employee',
            field=models.BooleanField(
                default=False,
                help_text='Activar para formularios de higiene personal, EPP, etc.',
                verbose_name='Requiere empleado inspeccionado',
            ),
        ),
    ]
