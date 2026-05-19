from django.conf import settings
from inventory.models import NumberSequence
from django.db import models
from django.utils import timezone


class Transfer(models.Model):
    STATUS_CHOICES = [
        ('DRAFT',      'Borrador'),
        ('DISPATCHED', 'Despachado'),
        ('PARTIAL',    'Recepción parcial'),
        ('RECEIVED',   'Recibido'),
        ('CANCELLED',  'Anulado'),
    ]
    number        = models.CharField('N° Traslado', max_length=30, unique=True)
    warehouse_from = models.ForeignKey('warehouses.Warehouse', on_delete=models.PROTECT,
                                        related_name='transfers_out', verbose_name='Bodega origen')
    warehouse_to   = models.ForeignKey('warehouses.Warehouse', on_delete=models.PROTECT,
                                        related_name='transfers_in', verbose_name='Bodega destino')
    requested_date = models.DateField('Fecha solicitud', default=timezone.localdate)
    notes          = models.TextField('Observaciones', blank=True)
    status         = models.CharField('Estado', max_length=12, choices=STATUS_CHOICES, default='DRAFT')
    created_by     = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                        related_name='transfers_created')
    dispatched_by  = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                        on_delete=models.PROTECT, related_name='transfers_dispatched')
    dispatched_at  = models.DateTimeField(null=True, blank=True)
    received_by    = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                        on_delete=models.PROTECT, related_name='transfers_received')
    received_at    = models.DateTimeField(null=True, blank=True)
    created_at     = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'traslado'
        verbose_name_plural = 'traslados'

    def save(self, *args, **kwargs):
        if not self.number:
            for _ in range(20):
                n = NumberSequence.next_value('transfer', start=1)
                candidate = f'TR-{n:06d}'
                if not Transfer.objects.filter(number=candidate).exists():
                    self.number = candidate
                    break
            else:
                raise ValueError('No se pudo asignar número de traslado único.')
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Traslado {self.number}"


    @property
    def can_dispatch(self):
        return self.status == 'DRAFT' and self.lines.exists()

    @property
    def can_receive(self):
        return self.status in ('DISPATCHED', 'PARTIAL')

    @property
    def can_cancel(self):
        return self.status in ('DRAFT',)


class TransferLine(models.Model):
    transfer      = models.ForeignKey(Transfer, on_delete=models.CASCADE, related_name='lines')
    product       = models.ForeignKey('catalog.Product', on_delete=models.PROTECT, verbose_name='Producto')
    lot           = models.ForeignKey('inventory.Lot', on_delete=models.PROTECT, verbose_name='Lote')
    storage_from  = models.ForeignKey('warehouses.Storage', on_delete=models.PROTECT,
                                       related_name='transfer_lines_from', verbose_name='Almacén origen')
    location_from = models.ForeignKey('warehouses.Location', on_delete=models.PROTECT,
                                       related_name='transfer_lines_from_loc', verbose_name='Ubicación origen')
    storage_to    = models.ForeignKey('warehouses.Storage', on_delete=models.PROTECT,
                                       related_name='transfer_lines_to', verbose_name='Almacén destino')
    location_to   = models.ForeignKey('warehouses.Location', on_delete=models.PROTECT,
                                       related_name='transfer_lines_to_loc', verbose_name='Ubicación destino')
    quantity_requested = models.DecimalField('Cant. solicitada', max_digits=14, decimal_places=3)
    quantity_dispatched = models.DecimalField('Cant. despachada', max_digits=14, decimal_places=3, default=0)
    quantity_received   = models.DecimalField('Cant. recibida',  max_digits=14, decimal_places=3, default=0)
    unit_cost     = models.DecimalField('Costo unit.', max_digits=14, decimal_places=4, default=0)

    class Meta:
        verbose_name = 'posición de traslado'

    def __str__(self):
        return f"{self.transfer.number} / {self.product.internal_code}"

    @property
    def pending_quantity(self):
        return self.quantity_requested - self.quantity_received
