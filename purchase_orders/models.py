from django.conf import settings
from inventory.models import NumberSequence
from django.db import models
from django.utils import timezone


class PurchaseOrder(models.Model):
    STATUS_CHOICES = [
        ('DRAFT', 'Borrador'),
        ('SENT', 'Enviada'),
        ('PARTIAL', 'Recepción parcial'),
        ('RECEIVED', 'Recibida'),
        ('CANCELLED', 'Anulada'),
    ]
    number = models.CharField(max_length=30, unique=True)
    supplier = models.ForeignKey('catalog.Supplier', on_delete=models.PROTECT, related_name='purchase_orders')
    warehouse = models.ForeignKey('warehouses.Warehouse', on_delete=models.PROTECT)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default='DRAFT')
    order_date = models.DateField(default=timezone.localdate)
    expected_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Orden de compra'
        verbose_name_plural = 'Órdenes de compra'

    def save(self, *args, **kwargs):
        if not self.number:
            # Retry loop: skip numbers already in use (e.g. inserted by seed_demo_data)
            for _ in range(20):
                n = NumberSequence.next_value('purchase_order', start=1)
                candidate = f'OC-{n:06d}'
                if not PurchaseOrder.objects.filter(number=candidate).exists():
                    self.number = candidate
                    break
            else:
                raise ValueError('No se pudo asignar número de OC único.')
        super().save(*args, **kwargs)

    def __str__(self):
        return f'OC {self.number} - {self.supplier}'

    @property
    def total(self):
        return sum(line.subtotal for line in self.lines.all())


class PurchaseOrderLine(models.Model):
    order = models.ForeignKey(PurchaseOrder, on_delete=models.CASCADE, related_name='lines')
    product = models.ForeignKey('catalog.Product', on_delete=models.PROTECT)
    quantity_ordered = models.DecimalField(max_digits=14, decimal_places=3)
    quantity_received = models.DecimalField(max_digits=14, decimal_places=3, default=0)
    unit_price = models.DecimalField(max_digits=14, decimal_places=4, default=0)
    notes = models.CharField(max_length=200, blank=True)

    @property
    def subtotal(self):
        return self.quantity_ordered * self.unit_price

    @property
    def pending_quantity(self):
        return self.quantity_ordered - self.quantity_received

    def __str__(self):
        return f'{self.order.number} / {self.product}'


class POReceipt(models.Model):
    """Recepción parcial o total de una OC."""
    order = models.ForeignKey(PurchaseOrder, on_delete=models.PROTECT, related_name='receipts')
    receipt_date = models.DateField(default=timezone.localdate)
    invoice_number = models.CharField(max_length=60, blank=True)
    delivery_note = models.CharField(max_length=60, blank=True)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Recepción OC {self.order.number} - {self.receipt_date}'


class POReceiptLine(models.Model):
    receipt = models.ForeignKey(POReceipt, on_delete=models.CASCADE, related_name='lines')
    order_line = models.ForeignKey(PurchaseOrderLine, on_delete=models.PROTECT)
    lot = models.ForeignKey('inventory.Lot', on_delete=models.PROTECT)
    storage = models.ForeignKey('warehouses.Storage', on_delete=models.PROTECT)
    location = models.ForeignKey('warehouses.Location', on_delete=models.PROTECT)
    quantity_received = models.DecimalField(max_digits=14, decimal_places=3)
    unit_cost = models.DecimalField(max_digits=14, decimal_places=4)
