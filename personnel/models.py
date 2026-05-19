from django.conf import settings
from django.db import models
from django.utils import timezone


class Department(models.Model):
    code    = models.CharField('Código', max_length=20, unique=True)
    name    = models.CharField('Nombre', max_length=100)
    active  = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Departamento'
        verbose_name_plural = 'Departamentos'
        ordering = ['name']

    def __str__(self): return f'{self.code} — {self.name}'


class JobPosition(models.Model):
    code    = models.CharField('Código', max_length=20, unique=True)
    name    = models.CharField('Cargo', max_length=100)
    active  = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Cargo'
        verbose_name_plural = 'Cargos'
        ordering = ['name']

    def __str__(self): return self.name


class Employee(models.Model):
    STATUS_CHOICES = [
        ('ACTIVE',      'Activo'),
        ('VACATION',    'Vacaciones'),
        ('LEAVE',       'Licencia médica'),
        ('SUSPENDED',   'Suspendido'),
        ('TERMINATED',  'Desvinculado'),
    ]
    CONTRACT_CHOICES = [
        ('INDEFINIDO',  'Contrato indefinido'),
        ('PLAZO',       'Contrato a plazo fijo'),
        ('HONORARIOS',  'Honorarios'),
        ('PRACTICA',    'Práctica'),
    ]

    # Identity
    employee_code   = models.CharField('Código empleado', max_length=20, unique=True, blank=True)
    first_name      = models.CharField('Nombres', max_length=80)
    last_name       = models.CharField('Apellidos', max_length=80)
    tax_id          = models.CharField('RUT', max_length=12, unique=True,
                                        help_text='Ej: 12.345.678-9')
    birth_date      = models.DateField('Fecha nacimiento', null=True, blank=True)
    photo           = models.ImageField('Foto', upload_to='personnel/photos/',
                                         null=True, blank=True)

    # Work info
    department      = models.ForeignKey(Department, null=True, blank=True,
                                         on_delete=models.SET_NULL, verbose_name='Departamento')
    position        = models.ForeignKey(JobPosition, null=True, blank=True,
                                         on_delete=models.SET_NULL, verbose_name='Cargo')
    warehouse       = models.ForeignKey('warehouses.Warehouse', null=True, blank=True,
                                         on_delete=models.SET_NULL,
                                         verbose_name='Bodega / Centro de trabajo')
    supervisor      = models.ForeignKey('self', null=True, blank=True,
                                         on_delete=models.SET_NULL, related_name='subordinates',
                                         verbose_name='Supervisor directo')

    # Contract
    contract_type   = models.CharField('Tipo contrato', max_length=20,
                                        choices=CONTRACT_CHOICES, default='INDEFINIDO')
    hire_date       = models.DateField('Fecha ingreso')
    termination_date= models.DateField('Fecha desvinculación', null=True, blank=True)
    base_salary     = models.DecimalField('Sueldo base', max_digits=14, decimal_places=2,
                                           default=0)

    # Status
    status          = models.CharField('Estado', max_length=15,
                                        choices=STATUS_CHOICES, default='ACTIVE')
    active          = models.BooleanField('Activo', default=True)

    # Contact
    email           = models.EmailField('Email', blank=True)
    phone           = models.CharField('Teléfono', max_length=20, blank=True)
    address         = models.CharField('Dirección', max_length=200, blank=True)
    emergency_contact = models.CharField('Contacto emergencia', max_length=100, blank=True)
    emergency_phone = models.CharField('Teléfono emergencia', max_length=20, blank=True)

    # Link to system user
    user            = models.OneToOneField(settings.AUTH_USER_MODEL, null=True, blank=True,
                                            on_delete=models.SET_NULL, related_name='employee_profile',
                                            verbose_name='Usuario del sistema')

    created_at      = models.DateTimeField(auto_now_add=True)
    updated_at      = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Empleado'
        verbose_name_plural = 'Empleados'
        ordering = ['last_name', 'first_name']

    def __str__(self):
        return f'{self.employee_code} — {self.last_name}, {self.first_name}'

    @property
    def full_name(self):
        return f'{self.first_name} {self.last_name}'

    def save(self, *args, **kwargs):
        if not self.employee_code:
            from inventory.models import NumberSequence
            n = NumberSequence.next_value('employee', start=1)
            self.employee_code = f'EMP-{n:05d}'
        super().save(*args, **kwargs)


DOC_TYPE_CHOICES = [
    ('CONTRATO',     'Contrato de trabajo'),
    ('FINIQUITO',    'Finiquito'),
    ('LIQUIDACION',  'Liquidación de sueldo'),
    ('EPP',          'Entrega de EPP'),
    ('REGLAMENTO',   'Reglamento interno'),
    ('CAPACITACION', 'Certificado capacitación'),
    ('MEDICO',       'Documento médico'),
    ('OTRO',         'Otro'),
]


class EmployeeDocument(models.Model):
    employee    = models.ForeignKey(Employee, on_delete=models.CASCADE,
                                     related_name='documents', verbose_name='Empleado')
    doc_type    = models.CharField('Tipo documento', max_length=20,
                                    choices=DOC_TYPE_CHOICES, default='OTRO')
    title       = models.CharField('Título / descripción', max_length=200)
    file        = models.FileField('Archivo', upload_to='personnel/documents/%Y/%m/')
    date        = models.DateField('Fecha documento')
    notes       = models.TextField('Notas', blank=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                     related_name='uploaded_employee_docs')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Documento empleado'
        verbose_name_plural = 'Documentos empleados'
        ordering = ['-date']

    def __str__(self):
        return f'{self.employee.full_name} — {self.get_doc_type_display()} ({self.date})'


class EPPDelivery(models.Model):
    """Registro de entrega de Equipos de Protección Personal."""
    employee        = models.ForeignKey(Employee, on_delete=models.CASCADE,
                                         related_name='epp_deliveries', verbose_name='Empleado')
    delivery_date   = models.DateField('Fecha entrega')
    items           = models.TextField('Ítems entregados',
                                        help_text='Un ítem por línea. Ej:\nCasco de seguridad x1\nGuantes de látex x3')
    signed          = models.BooleanField('Firmado por empleado', default=False)
    document        = models.FileField('Documento firmado', upload_to='personnel/epp/',
                                        null=True, blank=True)
    delivered_by    = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                         related_name='epp_deliveries_made')
    notes           = models.TextField('Notas', blank=True)

    class Meta:
        verbose_name = 'Entrega EPP'
        verbose_name_plural = 'Entregas EPP'
        ordering = ['-delivery_date']

    def __str__(self):
        return f'EPP {self.employee.full_name} — {self.delivery_date}'
