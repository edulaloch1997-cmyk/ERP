from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('inventory', '0003_movement_order_references'),
    ]
    operations = [
        migrations.AlterField(
            model_name='inventorymovement',
            name='material_document_number',
            field=models.CharField(
                blank=True, db_index=True, max_length=20,
                help_text='Número de documento material. Múltiples movimientos pueden compartir el mismo número (como en SAP).'
            ),
        ),
    ]
