from decimal import Decimal
from django.conf import settings
from django.db import models, transaction
from django.utils import timezone


class NumberSequence(models.Model):
    key = models.CharField(max_length=50, unique=True)
    current_value = models.PositiveBigIntegerField(default=0)

    def __str__(self):
        return f"{self.key}: {self.current_value}"

    @classmethod
    def next_value(cls, key: str, start: int = 500000001) -> int:
        with transaction.atomic():
            seq, _ = cls.objects.select_for_update().get_or_create(
                key=key,
                defaults={'current_value': start - 1},
            )
            seq.current_value += 1
            seq.save(update_fields=['current_value'])
            return seq.current_value


class MovementType(models.Model):
    NATURE_CHOICES = [('IN', 'Entrada'), ('OUT', 'Salida'), ('INT', 'Interno'), ('CTRL', 'Control')]
    code = models.CharField(max_length=5, unique=True)
    name = models.CharField(max_length=120)
    nature = models.CharField(max_length=4, choices=NATURE_CHOICES)
    affects_stock = models.BooleanField(default=True)
    active = models.BooleanField(default=True)
    legend = models.CharField(max_length=255, blank=True, help_text='Leyenda explicativa para el usuario')
    requires_supplier = models.BooleanField(default=False)
    requires_unit_cost = models.BooleanField(default=False)
    requires_invoice_number = models.BooleanField(default=False)
    requires_delivery_note_number = models.BooleanField(default=False)
    reverse_type = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL)

    def __str__(self):
        return f"{self.code} - {self.name}"


class Lot(models.Model):
    STATUS_CHOICES = [
        ('AVAILABLE', 'Disponible'),
        ('BLOCKED', 'Bloqueado'),
        ('QUARANTINE', 'Cuarentena'),
        ('EXPIRED', 'Vencido'),
        ('DEPLETED', 'Agotado')
    ]
    product = models.ForeignKey('catalog.Product', on_delete=models.PROTECT, related_name='lots')
    lot_number = models.CharField(max_length=50)
    supplier = models.ForeignKey('catalog.Supplier', null=True, blank=True, on_delete=models.PROTECT)
    production_date = models.DateField(null=True, blank=True)
    expiry_date = models.DateField(default='9999-12-31')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='AVAILABLE')
    notes = models.TextField(blank=True)

    class Meta:
        unique_together = [('product', 'lot_number')]

    def __str__(self):
        return f"{self.product.internal_code}/{self.lot_number}"

    @property
    def is_expired(self):
        return self.expiry_date and self.expiry_date < timezone.localdate()

    def update_status_by_expiry(self):
        if self.is_expired and self.status != 'EXPIRED':
            self.status = 'EXPIRED'
            self.save(update_fields=['status'])


class StockBalance(models.Model):
    product = models.ForeignKey('catalog.Product', on_delete=models.CASCADE)
    lot = models.ForeignKey(Lot, on_delete=models.CASCADE)
    warehouse = models.ForeignKey('warehouses.Warehouse', on_delete=models.CASCADE)
    storage = models.ForeignKey('warehouses.Storage', on_delete=models.CASCADE)
    location = models.ForeignKey('warehouses.Location', on_delete=models.CASCADE)
    quantity = models.DecimalField(max_digits=14, decimal_places=3, default=0)
    unit_cost = models.DecimalField(max_digits=14, decimal_places=4, default=0)
    blocked_for_count = models.BooleanField(default=False)

    class Meta:
        unique_together = [('product', 'lot', 'warehouse', 'storage', 'location')]

    def __str__(self):
        return f"{self.product} {self.quantity} @ {self.location}"


class InventoryMovement(models.Model):
    material_document_number = models.CharField(max_length=20, blank=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    posting_date = models.DateField(default=timezone.localdate, help_text='Fecha contable')
    document_date = models.DateField(default=timezone.localdate, help_text='Fecha del documento')
    movement_type = models.ForeignKey(MovementType, on_delete=models.PROTECT)
    product = models.ForeignKey('catalog.Product', on_delete=models.PROTECT)
    lot = models.ForeignKey(Lot, on_delete=models.PROTECT)
    supplier = models.ForeignKey('catalog.Supplier', null=True, blank=True, on_delete=models.PROTECT)
    warehouse_from = models.ForeignKey('warehouses.Warehouse', null=True, blank=True, on_delete=models.PROTECT, related_name='movements_from_wh')
    storage_from = models.ForeignKey('warehouses.Storage', null=True, blank=True, on_delete=models.PROTECT, related_name='movements_from_storage')
    location_from = models.ForeignKey('warehouses.Location', null=True, blank=True, on_delete=models.PROTECT, related_name='movements_from_loc')
    warehouse_to = models.ForeignKey('warehouses.Warehouse', null=True, blank=True, on_delete=models.PROTECT, related_name='movements_to_wh')
    storage_to = models.ForeignKey('warehouses.Storage', null=True, blank=True, on_delete=models.PROTECT, related_name='movements_to_storage')
    location_to = models.ForeignKey('warehouses.Location', null=True, blank=True, on_delete=models.PROTECT, related_name='movements_to_loc')
    quantity = models.DecimalField(max_digits=14, decimal_places=3)
    unit_cost = models.DecimalField(max_digits=14, decimal_places=4, default=0)
    total_cost = models.DecimalField(max_digits=16, decimal_places=4, default=0)
    reference          = models.CharField('Referencia', max_length=100, blank=True)
    purchase_order     = models.ForeignKey('purchase_orders.PurchaseOrder', null=True, blank=True,
                                            on_delete=models.SET_NULL, related_name='movements',
                                            verbose_name='Orden de compra')
    transfer_order     = models.ForeignKey('transfers.Transfer', null=True, blank=True,
                                            on_delete=models.SET_NULL, related_name='movements',
                                            verbose_name='Pedido de traslado')
    production_order   = models.ForeignKey('production.ProductionOrder', null=True, blank=True,
                                            on_delete=models.SET_NULL, related_name='movements',
                                            verbose_name='Orden de producción')
    invoice_number     = models.CharField(max_length=60, blank=True)
    invoice_file = models.FileField(upload_to='inventory/invoices/', blank=True, null=True)
    delivery_note_number = models.CharField(max_length=60, blank=True)
    delivery_note_file = models.FileField(upload_to='inventory/delivery_notes/', blank=True, null=True)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    related_movement = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL)

    class Meta:
        ordering = ['-created_at', '-id']

    @property
    def movement_legend(self):
        return self.movement_type.legend or self.movement_type.name

    def save(self, *args, **kwargs):
        if not self.material_document_number:
            self.material_document_number = str(NumberSequence.next_value('material_document'))
        self.total_cost = (self.quantity or Decimal('0')) * (self.unit_cost or Decimal('0'))
        super().save(*args, **kwargs)


class InventoryDocument(models.Model):
    STATUS_CHOICES = [('OPEN', 'Abierto'), ('COUNTED', 'Contado'), ('RECOUNT', 'Reconteo'), ('POSTED', 'Contabilizado')]
    number = models.CharField(max_length=30, unique=True, blank=True)
    warehouse = models.ForeignKey('warehouses.Warehouse', on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)
    posting_date = models.DateField(default=timezone.localdate)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='OPEN')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    notes = models.TextField(blank=True)

    def save(self, *args, **kwargs):
        if not self.number:
            for _ in range(20):
                n = NumberSequence.next_value('inventory_doc', start=1)
                candidate = f'IV-{n:06d}'
                if not InventoryDocument.objects.filter(number=candidate).exists():
                    self.number = candidate
                    break
        super().save(*args, **kwargs)

    def __str__(self):
        return self.number


class InventoryDocumentLine(models.Model):
    document = models.ForeignKey(InventoryDocument, on_delete=models.CASCADE, related_name='lines')
    stock_balance = models.ForeignKey(StockBalance, on_delete=models.PROTECT)
    counted_quantity = models.DecimalField(max_digits=14, decimal_places=3, null=True, blank=True)
    recount_quantity = models.DecimalField(max_digits=14, decimal_places=3, null=True, blank=True)
    posted = models.BooleanField(default=False)

    @property
    def system_quantity(self):
        return self.stock_balance.quantity

    @property
    def final_counted_quantity(self):
        return self.recount_quantity if self.recount_quantity is not None else self.counted_quantity

    @property
    def difference(self):
        if self.final_counted_quantity is None:
            return None
        return self.final_counted_quantity - self.system_quantity
