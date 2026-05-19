"""
PP — Planificación de producción
CS01/CS03  → Recipe (ya existe en recipes app, extendemos aquí)
COR1       → ProductionOrder (crear)
COR6N      → ProductionConfirmation (confirmar consumo MP)
CORT       → orden.post_goods_receipt() (notificar PT)
COOISPI    → listado de órdenes
"""
from decimal import Decimal
from django.conf import settings
from django.db import models, transaction
from django.utils import timezone


class BOM(models.Model):
    """
    Lista de materiales (Bill of Materials) — CS01/CS02/CS03.
    Reemplaza/extiende recipes con campos SAP adicionales.
    """
    code            = models.CharField('Código BOM', max_length=30, unique=True)
    product         = models.ForeignKey('catalog.Product', on_delete=models.PROTECT,
                                         related_name='boms', verbose_name='Producto terminado')
    base_qty        = models.DecimalField('Cantidad base', max_digits=14, decimal_places=3, default=1)
    base_unit       = models.ForeignKey('catalog.Unit', on_delete=models.PROTECT,
                                         verbose_name='UoM base')
    version         = models.CharField('Versión', max_length=20, default='1')
    valid_from      = models.DateField('Válido desde', default=timezone.localdate)
    valid_to        = models.DateField('Válido hasta', null=True, blank=True)
    yield_pct       = models.DecimalField('Rendimiento (%)', max_digits=5, decimal_places=2, default=100)
    notes           = models.TextField('Notas', blank=True)
    active          = models.BooleanField('Activo', default=True)
    warehouse       = models.ForeignKey('warehouses.Warehouse', null=True, blank=True,
                                         on_delete=models.SET_NULL,
                                         verbose_name='Bodega de producción',
                                         help_text='Bodega donde se fabricará este producto')

    class Meta:
        ordering = ['product__internal_code', 'version']
        verbose_name = 'lista de materiales (BOM)'
        verbose_name_plural = 'listas de materiales (BOM)'

    def __str__(self):
        return f'{self.code} — {self.product.internal_code} v{self.version}'


class BOMLine(models.Model):
    """Componente dentro de una BOM. Puede ser materia prima, subproducto HALB, o ensamble."""
    ITEM_TYPE_CHOICES = [('L', 'Material (L)'), ('T', 'Texto (T)'), ('R', 'Variable (R)')]
    LINE_ROLE_CHOICES = [
        ('MP',  'Materia prima / Insumo'),
        ('HALB','Subproducto (HALB) — preparación intermedia'),
        ('CO',  'Coproducto'),
    ]

    bom         = models.ForeignKey(BOM, on_delete=models.CASCADE, related_name='lines')
    item_number = models.PositiveIntegerField('N° posición', default=10)
    component   = models.ForeignKey('catalog.Product', on_delete=models.PROTECT,
                                     verbose_name='Componente / Subproducto')
    quantity    = models.DecimalField('Cantidad', max_digits=14, decimal_places=6)
    unit        = models.ForeignKey('catalog.Unit', on_delete=models.PROTECT,
                                     verbose_name='UoM')
    scrap_pct   = models.DecimalField('Merma (%)', max_digits=5, decimal_places=2, default=0)
    storage     = models.ForeignKey('warehouses.Storage', null=True, blank=True,
                                     on_delete=models.PROTECT, verbose_name='Almacén emisor')
    item_type   = models.CharField('Tipo posición', max_length=1,
                                    choices=ITEM_TYPE_CHOICES, default='L')
    line_role   = models.CharField('Rol en receta', max_length=5,
                                    choices=LINE_ROLE_CHOICES, default='MP')
    notes       = models.CharField('Texto posición', max_length=200, blank=True)

    class Meta:
        ordering = ['item_number']
        unique_together = [('bom', 'item_number')]

    def __str__(self):
        return f'{self.bom.code}/{self.item_number:04d} — {self.component.internal_code}'

    @property
    def qty_with_scrap(self):
        return self.quantity * (1 + self.scrap_pct / 100)


class ProductionOrder(models.Model):
    """
    Orden de fabricación — COR1/COR2/COR3.
    Ciclo: CREATED → RELEASED → PARTIALLY_CONFIRMED → CONFIRMED → CLOSED
    """
    STATUS_CHOICES = [
        ('CREATED',   'Creada'),
        ('RELEASED',  'Liberada'),
        ('PARTIAL',   'Confirmación parcial'),
        ('CONFIRMED', 'Confirmada'),
        ('CLOSED',    'Cerrada'),
        ('CANCELLED', 'Anulada'),
    ]

    number       = models.CharField('N° Orden', max_length=20, unique=True, blank=True)
    bom          = models.ForeignKey(BOM, on_delete=models.PROTECT,
                                      verbose_name='BOM / Receta')
    product      = models.ForeignKey('catalog.Product', on_delete=models.PROTECT,
                                      verbose_name='Producto a fabricar')
    target_qty   = models.DecimalField('Cantidad planificada', max_digits=14, decimal_places=3)
    produced_qty = models.DecimalField('Cantidad producida', max_digits=14, decimal_places=3, default=0)
    unit         = models.ForeignKey('catalog.Unit', on_delete=models.PROTECT,
                                      verbose_name='UoM')
    warehouse    = models.ForeignKey('warehouses.Warehouse', on_delete=models.PROTECT,
                                      verbose_name='Centro producción')
    storage_pt   = models.ForeignKey('warehouses.Storage', null=True, blank=True,
                                      on_delete=models.PROTECT,
                                      related_name='prod_orders_pt',
                                      verbose_name='Almacén entrada PT')
    location_pt  = models.ForeignKey('warehouses.Location', null=True, blank=True,
                                      on_delete=models.PROTECT,
                                      related_name='prod_orders_pt',
                                      verbose_name='Ubicación entrada PT')
    planned_start = models.DateField('Fecha inicio planificada', default=timezone.localdate)
    planned_end   = models.DateField('Fecha fin planificada', default=timezone.localdate)
    actual_start  = models.DateField('Fecha inicio real', null=True, blank=True)
    actual_end    = models.DateField('Fecha fin real', null=True, blank=True)
    status       = models.CharField('Estado', max_length=12, choices=STATUS_CHOICES,
                                     default='CREATED')
    notes        = models.TextField('Notas', blank=True)
    created_by   = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                      related_name='production_orders_created')
    created_at   = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'orden de fabricación'
        verbose_name_plural = 'órdenes de fabricación'

    def save(self, *args, **kwargs):
        if not self.number:
            from inventory.models import NumberSequence
            for _ in range(20):
                n = NumberSequence.next_value('production_order', start=1)
                candidate = f'OP-{n:06d}'
                if not ProductionOrder.objects.filter(number=candidate).exists():
                    self.number = candidate
                    break
            else:
                raise ValueError('No se pudo asignar número de orden de producción único.')
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.number} — {self.product.internal_code}'

    @property
    def pending_qty(self):
        return self.target_qty - self.produced_qty

    def get_component_requirements(self):
        """Calculate component requirements based on target_qty and BOM."""
        factor = self.target_qty / self.bom.base_qty
        reqs = []
        for line in self.bom.lines.select_related('component__unit', 'storage'):
            reqs.append({
                'line':       line,
                'component':  line.component,
                'qty_needed': line.qty_with_scrap * factor,
                'unit':       line.unit,
                'storage':    line.storage,
            })
        return reqs


class ProductionOrderComponent(models.Model):
    """
    Componente reservado para la orden — generado al liberar.
    Tracks actual vs planned consumption.
    """
    order           = models.ForeignKey(ProductionOrder, on_delete=models.CASCADE,
                                         related_name='components')
    component       = models.ForeignKey('catalog.Product', on_delete=models.PROTECT)
    qty_planned     = models.DecimalField('Cant. planificada', max_digits=14, decimal_places=6)
    qty_issued      = models.DecimalField('Cant. consumida', max_digits=14, decimal_places=6, default=0)
    unit            = models.ForeignKey('catalog.Unit', on_delete=models.PROTECT)
    storage         = models.ForeignKey('warehouses.Storage', null=True, blank=True,
                                         on_delete=models.PROTECT)
    lot             = models.ForeignKey('inventory.Lot', null=True, blank=True,
                                         on_delete=models.PROTECT)

    @property
    def qty_pending(self):
        return self.qty_planned - self.qty_issued

    def __str__(self):
        return f'{self.order.number}/{self.component.internal_code}'


class ProductionConfirmation(models.Model):
    """
    COR6N — Confirmación de consumo de materias primas.
    Genera movimientos 261 (consumo a producción).
    """
    order         = models.ForeignKey(ProductionOrder, on_delete=models.PROTECT,
                                       related_name='confirmations')
    confirmation_date = models.DateField(default=timezone.localdate)
    notes         = models.TextField(blank=True)
    created_by    = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at    = models.DateTimeField(auto_now_add=True)
    posted        = models.BooleanField(default=False)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Conf {self.order.number} — {self.confirmation_date}'


class ProductionConfirmationLine(models.Model):
    """Línea de confirmación: qué componente, qué cantidad, desde qué lote."""
    confirmation = models.ForeignKey(ProductionConfirmation, on_delete=models.CASCADE,
                                      related_name='lines')
    component    = models.ForeignKey('catalog.Product', on_delete=models.PROTECT)
    lot          = models.ForeignKey('inventory.Lot', on_delete=models.PROTECT)
    warehouse    = models.ForeignKey('warehouses.Warehouse', on_delete=models.PROTECT)
    storage      = models.ForeignKey('warehouses.Storage', on_delete=models.PROTECT)
    location     = models.ForeignKey('warehouses.Location', on_delete=models.PROTECT)
    quantity     = models.DecimalField(max_digits=14, decimal_places=6)
    unit         = models.ForeignKey('catalog.Unit', on_delete=models.PROTECT)
