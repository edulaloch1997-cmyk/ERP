from django.db import models


class Unit(models.Model):
    code = models.CharField('Código', max_length=10, unique=True)
    name = models.CharField('Nombre', max_length=50)

    class Meta:
        verbose_name = 'unidad de medida'
        verbose_name_plural = 'unidades de medida'
        ordering = ['code']

    def __str__(self):
        return self.code


class Category(models.Model):
    code = models.CharField('Código', max_length=20, unique=True)
    name = models.CharField('Nombre', max_length=100)

    class Meta:
        verbose_name = 'categoría'
        verbose_name_plural = 'categorías'
        ordering = ['name']

    def __str__(self):
        return f"{self.code} - {self.name}"


class AssetType(models.Model):
    code          = models.CharField('Código', max_length=20, unique=True)
    name          = models.CharField('Nombre', max_length=100)
    requires_plate = models.BooleanField('Requiere patente', default=False)
    description   = models.TextField('Descripción', blank=True)

    class Meta:
        verbose_name = 'tipo de activo'
        verbose_name_plural = 'tipos de activo'
        ordering = ['name']

    def __str__(self):
        return f"{self.code} - {self.name}"


class Supplier(models.Model):
    TYPE_CHOICES = [('NAC', 'Nacional'), ('IMP', 'Importado')]
    CURRENCY_CHOICES = [('CLP', 'Peso CLP'), ('USD', 'Dólar USD'), ('EUR', 'Euro EUR')]

    code          = models.CharField('Código proveedor', max_length=20, unique=True)
    tax_id        = models.CharField('RUT / Tax ID', max_length=20, unique=True)
    name          = models.CharField('Razón social', max_length=120)
    short_name    = models.CharField('Nombre corto', max_length=80, blank=True)
    supplier_type = models.CharField('Tipo', max_length=3, choices=TYPE_CHOICES, default='NAC')
    country       = models.CharField('País', max_length=80, blank=True, default='Chile')
    currency      = models.CharField('Moneda', max_length=3, choices=CURRENCY_CHOICES, default='CLP')
    payment_terms = models.CharField('Condición pago', max_length=60, blank=True,
                                      help_text='Ej: 30 días, Contado, 60 días')
    incoterm      = models.CharField('Incoterm', max_length=10, blank=True,
                                      help_text='Ej: CIF, FOB, EXW')
    email         = models.EmailField('Correo', blank=True)
    phone         = models.CharField('Teléfono', max_length=30, blank=True)
    address       = models.CharField('Dirección', max_length=200, blank=True)
    contact_name  = models.CharField('Contacto comercial', max_length=100, blank=True)
    lead_time_days = models.PositiveIntegerField('Plazo entrega (días)', default=0)
    active        = models.BooleanField('Activo', default=True)
    notes         = models.TextField('Notas', blank=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'proveedor'
        verbose_name_plural = 'proveedores'

    def __str__(self):
        return f"{self.code} - {self.name}"


# ── SAP-style Material Master ──────────────────────────────────────────────
class Product(models.Model):
    """
    Maestro de materiales — equivalente SAP MM.
    Organizado en vistas (pestañas): Básico, Compras, MRP, Calidad, Contabilidad.
    """
    # ── Tipo de material ────────────────────────────────────────────────────
    TYPE_CHOICES = [
        ('MP',  'Materia Prima'),
        ('IN',  'Insumo'),
        ('PT',  'Producto Terminado'),
        ('SF',  'Semiterminado / Subproducto'),
        ('HA',  'HALB — Semiterminado cocina'),
        ('FE',  'FERT — Terminado envasado'),
        ('EN',  'Envase / Embalaje'),
        ('SV',  'Servicio'),
        ('RE',  'Repuesto'),
    ]
    PRICE_CTRL_CHOICES = [('S', 'Precio estándar (S)'), ('V', 'Precio variable / AVCO (V)')]
    MRP_TYPE_CHOICES   = [
        ('ND', 'Sin MRP'),
        ('PD', 'MRP (punto de pedido)'),
        ('VB', 'Reposición manual'),
        ('VM', 'Consumo variable'),
    ]
    PROC_TYPE_CHOICES  = [('E', 'Fabricación propia'), ('F', 'Compra externa'), ('X', 'Ambos')]

    # ── Vista: Datos básicos / generales ────────────────────────────────────
    internal_code = models.CharField('Código material', max_length=30, unique=True, blank=True)
    barcode       = models.CharField('Código barras / EAN', max_length=50, unique=True, blank=True, null=True)
    name          = models.CharField('Descripción material', max_length=200)
    name_short    = models.CharField('Descripción corta', max_length=40, blank=True)
    category      = models.ForeignKey(Category, on_delete=models.PROTECT, verbose_name='Grupo material')
    unit          = models.ForeignKey(Unit, on_delete=models.PROTECT,
                                       related_name='products_base', verbose_name='UoM base')
    unit_purchase = models.ForeignKey(Unit, null=True, blank=True, on_delete=models.PROTECT,
                                       related_name='products_purchase', verbose_name='UoM compra')
    product_type  = models.CharField('Tipo material', max_length=2, choices=TYPE_CHOICES, default='MP')
    weight_gross  = models.DecimalField('Peso bruto (kg)', max_digits=10, decimal_places=3, default=0)
    weight_net    = models.DecimalField('Peso neto (kg)', max_digits=10, decimal_places=3, default=0)
    active        = models.BooleanField('Activo', default=True)
    image         = models.ImageField('Imagen', upload_to='products/', blank=True, null=True)

    # ── Vista: Gestión de lotes / caducidad ─────────────────────────────────
    controls_lot    = models.BooleanField('Control por lote', default=True)
    controls_expiry = models.BooleanField('Control vencimiento', default=True)
    shelf_life_days = models.PositiveIntegerField('Vida útil (días)', default=0)
    min_remaining_shelf_life = models.PositiveIntegerField(
        'Vida útil mínima restante (días)', default=0,
        help_text='Días mínimos de vida útil al ingresar')

    # ── Vista: Compras ───────────────────────────────────────────────────────
    purchasing_group  = models.CharField('Grupo compras', max_length=30, blank=True)
    purchase_order_unit = models.ForeignKey(Unit, null=True, blank=True, on_delete=models.PROTECT,
                                             related_name='products_po', verbose_name='UoM pedido compra')
    min_order_qty     = models.DecimalField('Cantidad mínima pedido', max_digits=14, decimal_places=3, default=0)
    price_unit        = models.DecimalField('Precio por unidad de precio', max_digits=14, decimal_places=4, default=0)
    price_unit_qty    = models.PositiveIntegerField('Cantidad base precio', default=1)
    lead_time_days    = models.PositiveIntegerField('Plazo entrega (días)', default=0)
    overdelivery_tol  = models.DecimalField('Tolerancia sobreentrega (%)', max_digits=5, decimal_places=2, default=10)
    underdelivery_tol = models.DecimalField('Tolerancia subentrega (%)', max_digits=5, decimal_places=2, default=5)
    gr_processing_time = models.PositiveIntegerField('Tiempo proceso recepción (días)', default=0)
    suppliers         = models.ManyToManyField(Supplier, blank=True, related_name='products',
                                               verbose_name='Proveedores habilitados')

    # ── Vista: MRP / Planificación ───────────────────────────────────────────
    mrp_type          = models.CharField('Tipo MRP', max_length=2, choices=MRP_TYPE_CHOICES, default='ND')
    proc_type         = models.CharField('Tipo aprovisionamiento', max_length=1,
                                          choices=PROC_TYPE_CHOICES, default='F')
    reorder_point     = models.DecimalField('Punto de reorden', max_digits=14, decimal_places=3, default=0)
    min_stock         = models.DecimalField('Stock mínimo', max_digits=14, decimal_places=3, default=0)
    max_stock         = models.DecimalField('Stock máximo', max_digits=14, decimal_places=3, default=0)
    lot_size          = models.DecimalField('Tamaño de lote MRP', max_digits=14, decimal_places=3, default=0)
    safety_stock      = models.DecimalField('Stock de seguridad', max_digits=14, decimal_places=3, default=0)

    # ── Vista: Contabilidad / Valoración ────────────────────────────────────
    price_control     = models.CharField('Control precio', max_length=1,
                                          choices=PRICE_CTRL_CHOICES, default='V')
    standard_cost     = models.DecimalField('Precio estándar', max_digits=14, decimal_places=4, default=0)
    moving_avg_price  = models.DecimalField('Precio medio móvil', max_digits=14, decimal_places=4, default=0)
    last_purchase_price = models.DecimalField('Último precio compra', max_digits=14, decimal_places=4, default=0)
    valuation_class   = models.CharField('Clase valoración', max_length=10, blank=True,
                                          help_text='Ej: 3000 MP, 7900 PT')
    sale_price        = models.DecimalField('Precio venta', max_digits=14, decimal_places=4, default=0)
    tax_rate          = models.DecimalField('IVA (%)', max_digits=5, decimal_places=2, default=19)

    # ── Vista: Calidad ───────────────────────────────────────────────────────
    qm_active         = models.BooleanField('Control calidad activo', default=False)
    qm_inspection_type = models.CharField('Tipo inspección', max_length=60, blank=True,
                                           help_text='Ej: 01 Inspección recepción, 04 Producción')
    certificate_required = models.BooleanField('Requiere certificado proveedor', default=False)

    class Meta:
        ordering = ['internal_code']
        verbose_name = 'material'
        verbose_name_plural = 'materiales'

    def __str__(self):
        return f"{self.internal_code} - {self.name}"

    # Prefix per material type used for auto-numbering
    TYPE_PREFIX = {
        'MP': 'MP',
        'IN': 'IN',
        'PT': 'PT',
        'SF': 'SF',
        'HA': 'HA',
        'FE': 'FE',
        'EN': 'EN',
        'SV': 'SV',
        'RE': 'RE',
    }

    def save(self, *args, **kwargs):
        if not self.internal_code:
            from inventory.models import NumberSequence
            prefix = self.TYPE_PREFIX.get(self.product_type, 'MAT')
            key    = f'product_{prefix}'
            for _ in range(20):
                n         = NumberSequence.next_value(key, start=1)
                candidate = f'{prefix}-{n:07d}'
                if not Product.objects.filter(internal_code=candidate).exists():
                    self.internal_code = candidate
                    break
            else:
                raise ValueError(f'No se pudo asignar código automático para tipo {prefix}.')
        super().save(*args, **kwargs)

    @property
    def current_price(self):
        if self.price_control == 'S':
            return self.standard_cost
        return self.moving_avg_price or self.standard_cost


class UnitConversion(models.Model):
    """
    Factor de conversión entre unidades.
    Ej: 1 CJ = 12 UN  →  from_unit=CJ, to_unit=UN, factor=12
    """
    from_unit = models.ForeignKey(Unit, on_delete=models.CASCADE,
                                   related_name='conversions_from', verbose_name='Unidad origen')
    to_unit   = models.ForeignKey(Unit, on_delete=models.CASCADE,
                                   related_name='conversions_to',   verbose_name='Unidad destino')
    factor    = models.DecimalField('Factor conversión', max_digits=14, decimal_places=6,
                                     help_text='1 unidad origen = factor unidades destino')

    class Meta:
        unique_together = [('from_unit', 'to_unit')]
        verbose_name = 'conversión de unidad'
        verbose_name_plural = 'conversiones de unidades'

    def __str__(self):
        return f'1 {self.from_unit.code} = {self.factor} {self.to_unit.code}'

    @classmethod
    def convert(cls, qty, from_unit, to_unit):
        """Convert qty from from_unit to to_unit. Returns None if no conversion found."""
        if from_unit == to_unit:
            return qty
        try:
            conv = cls.objects.get(from_unit=from_unit, to_unit=to_unit)
            return qty * conv.factor
        except cls.DoesNotExist:
            pass
        try:
            conv = cls.objects.get(from_unit=to_unit, to_unit=from_unit)
            return qty / conv.factor
        except cls.DoesNotExist:
            return None


class MaterialSubstitute(models.Model):
    """
    Materiales sustitutos/equivalentes para planificación PP.
    Ej: Leche descremada marca X puede ser reemplazada por marca Y.
    """
    PRIORITY_CHOICES = [(1,'1 — Principal'),(2,'2 — Alternativo'),(3,'3 — Emergencia')]

    product    = models.ForeignKey('Product', on_delete=models.CASCADE,
                                    related_name='substitutes', verbose_name='Material principal')
    substitute = models.ForeignKey('Product', on_delete=models.CASCADE,
                                    related_name='substitute_for', verbose_name='Material sustituto')
    factor     = models.DecimalField('Factor uso', max_digits=8, decimal_places=4, default=1,
                                      help_text='Cantidad de sustituto por unidad del principal')
    priority   = models.IntegerField('Prioridad', choices=PRIORITY_CHOICES, default=2)
    notes      = models.CharField('Notas', max_length=200, blank=True)
    active     = models.BooleanField('Activo', default=True)

    class Meta:
        unique_together = [('product', 'substitute')]
        verbose_name = 'material sustituto'
        verbose_name_plural = 'materiales sustitutos'

    def __str__(self):
        return f'{self.product.internal_code} → {self.substitute.internal_code} (x{self.factor})'
