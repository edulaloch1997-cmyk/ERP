from django.conf import settings
from django.db import models
from django.utils import timezone


class Customer(models.Model):
    code = models.CharField('Código', max_length=20, unique=True, blank=True)
    tax_id = models.CharField('RUT / Tax ID', max_length=20, unique=True)
    name = models.CharField('Razón social', max_length=120)
    short_name = models.CharField('Nombre corto', max_length=80, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=30, blank=True)
    address = models.CharField(max_length=200, blank=True)
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'Cliente'
        verbose_name_plural = 'Clientes'

    def save(self, *args, **kwargs):
        if not self.code:
            from inventory.models import NumberSequence
            import re
            # Base number for this RUT
            base_key = f'customer_{re.sub(r"[^0-9]", "", self.tax_id or "0")}'
            # Count existing customers with same RUT base
            same_rut = Customer.objects.filter(tax_id=self.tax_id).exclude(pk=self.pk)
            suffix = same_rut.count() + 1
            # Generate base sequence number
            n = NumberSequence.next_value('customer', start=1)
            self.code = f'CLI-{n:06d}-{suffix}'
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.code} - {self.name}'


class SalesOrder(models.Model):
    STATUS_CHOICES = [
        ('DRAFT', 'Borrador'),
        ('CONFIRMED', 'Confirmado'),
        ('PICKING', 'En preparación'),
        ('DISPATCHED', 'Despachado'),
        ('CANCELLED', 'Anulado'),
    ]
    number = models.CharField(max_length=30, unique=True, blank=True)
    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name='orders')
    warehouse = models.ForeignKey('warehouses.Warehouse', on_delete=models.PROTECT)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default='DRAFT')
    order_date = models.DateField(default=timezone.localdate)
    requested_date = models.DateField(null=True, blank=True)
    delivery_address = models.CharField(max_length=200, blank=True)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Pedido de venta'
        verbose_name_plural = 'Pedidos de venta'

    def save(self, *args, **kwargs):
        if not self.number:
            from inventory.models import NumberSequence
            for _ in range(20):
                n = NumberSequence.next_value('sales_order', start=1)
                candidate = f'PV-{n:06d}'
                if not SalesOrder.objects.filter(number=candidate).exists():
                    self.number = candidate
                    break
        super().save(*args, **kwargs)

    def __str__(self):
        return f'PV {self.number} - {self.customer}'

    @property
    def total(self):
        return sum(line.subtotal for line in self.lines.all())


class SalesOrderLine(models.Model):
    order = models.ForeignKey(SalesOrder, on_delete=models.CASCADE, related_name='lines')
    product = models.ForeignKey('catalog.Product', on_delete=models.PROTECT)
    quantity_ordered = models.DecimalField(max_digits=14, decimal_places=3)
    quantity_dispatched = models.DecimalField(max_digits=14, decimal_places=3, default=0)
    unit_price = models.DecimalField(max_digits=14, decimal_places=4, default=0)
    notes = models.CharField(max_length=200, blank=True)

    @property
    def subtotal(self):
        return self.quantity_ordered * self.unit_price

    @property
    def pending_quantity(self):
        return self.quantity_ordered - self.quantity_dispatched


class Dispatch(models.Model):
    """Documento de despacho que descuenta stock y genera movimiento 641/salida."""
    order = models.ForeignKey(SalesOrder, on_delete=models.PROTECT, related_name='dispatches')
    dispatch_date = models.DateField(default=timezone.localdate)
    delivery_note_number = models.CharField(max_length=60, blank=True)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Despacho {self.order.number} - {self.dispatch_date}'


class DispatchLine(models.Model):
    dispatch = models.ForeignKey(Dispatch, on_delete=models.CASCADE, related_name='lines')
    order_line = models.ForeignKey(SalesOrderLine, on_delete=models.PROTECT)
    lot = models.ForeignKey('inventory.Lot', on_delete=models.PROTECT)
    storage = models.ForeignKey('warehouses.Storage', on_delete=models.PROTECT)
    location = models.ForeignKey('warehouses.Location', on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=14, decimal_places=3)
