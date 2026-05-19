import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('inventory', '0002_inventorydocument_number_blank'),
        ('purchase_orders', '0001_initial'),
        ('transfers', '0001_initial'),
        ('production', '0001_initial'),
    ]
    operations = [
        migrations.AddField(
            model_name='inventorymovement',
            name='purchase_order',
            field=models.ForeignKey(
                blank=True, null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='movements',
                to='purchase_orders.purchaseorder',
                verbose_name='Orden de compra',
            ),
        ),
        migrations.AddField(
            model_name='inventorymovement',
            name='transfer_order',
            field=models.ForeignKey(
                blank=True, null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='movements',
                to='transfers.transfer',
                verbose_name='Pedido de traslado',
            ),
        ),
        migrations.AddField(
            model_name='inventorymovement',
            name='production_order',
            field=models.ForeignKey(
                blank=True, null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='movements',
                to='production.productionorder',
                verbose_name='Orden de producción',
            ),
        ),
    ]
