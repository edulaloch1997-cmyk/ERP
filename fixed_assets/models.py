from django.db import models

class FixedAsset(models.Model):
    STATUS_CHOICES = [
        ('ACTIVE', 'Activo'),
        ('MAINTENANCE', 'En mantención'),
        ('INACTIVE', 'Inactivo'),
        ('DISPOSED', 'Dado de baja'),
    ]
    code = models.CharField('Código activo', max_length=30, unique=True, blank=True)
    name = models.CharField('Nombre activo', max_length=150)
    description = models.TextField('Descripción', blank=True)
    asset_type = models.ForeignKey('catalog.AssetType', on_delete=models.PROTECT, verbose_name='Tipo de activo')
    supplier = models.ForeignKey('catalog.Supplier', null=True, blank=True, on_delete=models.PROTECT, verbose_name='Proveedor')
    warehouse = models.ForeignKey('warehouses.Warehouse', null=True, blank=True, on_delete=models.PROTECT, verbose_name='Bodega')
    brand = models.CharField('Marca', max_length=80, blank=True)
    model = models.CharField('Modelo', max_length=80, blank=True)
    serial_number = models.CharField('Número de serie', max_length=80, blank=True)
    plate = models.CharField('Patente', max_length=20, blank=True)
    purchase_date = models.DateField('Fecha compra', null=True, blank=True)
    start_use_date = models.DateField('Fecha puesta en marcha', null=True, blank=True)
    purchase_value = models.DecimalField('Valor compra', max_digits=16, decimal_places=2, default=0)
    useful_life_years = models.PositiveIntegerField('Vida útil (años)', default=0)
    residual_value = models.DecimalField('Valor residual', max_digits=16, decimal_places=2, default=0)
    current_value = models.DecimalField('Valor actual', max_digits=16, decimal_places=2, default=0)
    status = models.CharField('Estado', max_length=20, choices=STATUS_CHOICES, default='ACTIVE')
    active = models.BooleanField('Activo', default=True)

    class Meta:
        ordering = ['code']

    def save(self, *args, **kwargs):
        if not self.code:
            from inventory.models import NumberSequence
            asset_type_prefix = 'ACT'
            if self.asset_type_id:
                try:
                    asset_type_prefix = self.asset_type.code[:3].upper()
                except Exception:
                    pass
            key = f'asset_{asset_type_prefix}'
            for _ in range(20):
                n = NumberSequence.next_value(key, start=1)
                candidate = f'{asset_type_prefix}-{n:05d}'
                if not FixedAsset.objects.filter(code=candidate).exists():
                    self.code = candidate
                    break
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.code} - {self.name}"
