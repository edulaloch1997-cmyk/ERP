from django.contrib.auth.models import AbstractUser
from django.db import models


MODULE_CHOICES = [
    ('inventory',       'Inventario / MIGO'),
    ('warehouses',      'Bodegas y almacenes'),
    ('catalog',         'Catálogo de materiales'),
    ('purchase_orders', 'Compras (OC)'),
    ('transfers',       'Pedidos de traslado'),
    ('sales',           'Pedidos de venta'),
    ('production',      'Producción (BOM / OP)'),
    ('quality',         'Calidad (QM)'),
    ('maintenance',     'Mantención (PM)'),
    ('fixed_assets',    'Activos fijos'),
    ('reports',         'Reportes'),
    ('imports_app',     'Importación masiva'),
    ('users',           'Gestión de usuarios'),
]


class User(AbstractUser):
    employee_code           = models.CharField('Código empleado', max_length=30, blank=True)
    can_change_posting_date = models.BooleanField('Puede cambiar fecha contable', default=False)
    is_quality_validator    = models.BooleanField('Validador de calidad', default=False,
                                help_text='Puede aprobar/rechazar registros de calidad')

    allowed_warehouses     = models.ManyToManyField(
        'warehouses.Warehouse', blank=True, related_name='allowed_users',
        verbose_name='Bodegas permitidas',
        help_text='Vacío = todas las bodegas')
    allowed_movement_types = models.ManyToManyField(
        'inventory.MovementType', blank=True, related_name='allowed_users',
        verbose_name='Clases de movimiento permitidas',
        help_text='Vacío = todas las clases')
    allowed_modules        = models.JSONField(
        'Módulos con acceso', default=list, blank=True,
        help_text='Lista de módulos habilitados. Vacío = todos los módulos.')

    def can_use_movement_type(self, movement_type):
        if self.is_superuser:
            return True
        qs = self.allowed_movement_types
        return not qs.exists() or qs.filter(pk=movement_type.pk).exists()

    def can_access_module(self, module_name):
        """Return True if user has access to a given module."""
        if self.is_superuser or not self.is_active:
            return self.is_superuser
        if not self.allowed_modules:
            return True   # empty list = all modules allowed
        return module_name in self.allowed_modules

    def can_access_warehouse(self, warehouse):
        if self.is_superuser:
            return True
        qs = self.allowed_warehouses
        return not qs.exists() or qs.filter(pk=warehouse.pk).exists()

    class Meta:
        verbose_name        = 'Usuario'
        verbose_name_plural = 'Usuarios'
