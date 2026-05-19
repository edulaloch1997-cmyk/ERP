from django.conf import settings
from django.db import models
from django.utils import timezone

class LotQualityRecord(models.Model):
    STATUS_CHOICES = [('REL', 'Liberado'), ('BLK', 'Bloqueado'), ('QTN', 'Cuarentena'), ('REJ', 'Rechazado')]
    lot = models.ForeignKey('inventory.Lot', on_delete=models.CASCADE, related_name='quality_records')
    inspection_date = models.DateField()
    status = models.CharField(max_length=3, choices=STATUS_CHOICES, default='REL')
    result = models.CharField(max_length=120, blank=True)
    observations = models.TextField(blank=True)

    def __str__(self):
        return f"{self.lot} - {self.get_status_display()}"

class QualityControlPoint(models.Model):
    quality_record = models.ForeignKey(LotQualityRecord, on_delete=models.CASCADE, related_name='control_points')
    name = models.CharField(max_length=120)
    execution_date = models.DateField()
    result = models.CharField(max_length=120, blank=True)
    observations = models.TextField(blank=True)

class QualityAttachment(models.Model):
    quality_record = models.ForeignKey(LotQualityRecord, null=True, blank=True, on_delete=models.CASCADE, related_name='attachments')
    control_point = models.ForeignKey(QualityControlPoint, null=True, blank=True, on_delete=models.CASCADE, related_name='attachments')
    file = models.FileField(upload_to='quality/')
    name = models.CharField(max_length=150)
    uploaded_at = models.DateTimeField(auto_now_add=True)


# ── HACCP — Puntos Críticos de Control ────────────────────────────────────

class HACCPProcess(models.Model):
    """Proceso o línea productiva con PCC definidos."""
    code    = models.CharField('Código proceso', max_length=20, unique=True)
    name    = models.CharField('Nombre proceso', max_length=120)
    description = models.TextField('Descripción', blank=True)
    active  = models.BooleanField('Activo', default=True)

    class Meta:
        verbose_name = 'proceso HACCP'
        verbose_name_plural = 'procesos HACCP'
        ordering = ['code']

    def __str__(self):
        return f'{self.code} — {self.name}'


class CriticalControlPoint(models.Model):
    """PCC — Punto Crítico de Control."""
    HAZARD_CHOICES = [
        ('B', 'Biológico'),
        ('Q', 'Químico'),
        ('F', 'Físico'),
        ('A', 'Alérgeno'),
    ]
    process       = models.ForeignKey(HACCPProcess, on_delete=models.CASCADE,
                                       related_name='ccps', verbose_name='Proceso')
    number        = models.CharField('N° PCC', max_length=10)
    name          = models.CharField('Nombre PCC', max_length=150)
    hazard_type   = models.CharField('Tipo peligro', max_length=1, choices=HAZARD_CHOICES)
    hazard_description = models.TextField('Descripción del peligro')
    critical_limit = models.CharField('Límite crítico', max_length=200,
                                       help_text='Ej: Temperatura ≥ 72°C por 15 segundos')
    monitoring_procedure = models.TextField('Procedimiento de monitoreo')
    corrective_action    = models.TextField('Acción correctiva')
    verification         = models.TextField('Verificación', blank=True)
    frequency            = models.CharField('Frecuencia', max_length=80,
                                             help_text='Ej: Cada hora, Cada lote, Diario')
    responsible          = models.CharField('Responsable', max_length=100, blank=True)
    active               = models.BooleanField('Activo', default=True)

    class Meta:
        unique_together = [('process', 'number')]
        ordering = ['process', 'number']
        verbose_name = 'punto crítico de control (PCC)'
        verbose_name_plural = 'puntos críticos de control (PCC)'

    def __str__(self):
        return f'PCC {self.number} — {self.name} ({self.process.code})'


class HACCPRecord(models.Model):
    """Registro de monitoreo de un PCC."""
    STATUS_CHOICES = [
        ('OK',   'Dentro de límites'),
        ('WARN', 'Advertencia'),
        ('FAIL', 'Fuera de límite crítico'),
        ('CA',   'Acción correctiva aplicada'),
    ]
    ccp           = models.ForeignKey(CriticalControlPoint, on_delete=models.PROTECT,
                                       related_name='records', verbose_name='PCC')
    record_date   = models.DateTimeField('Fecha y hora', default=timezone.now)
    measured_value = models.CharField('Valor medido', max_length=100)
    status        = models.CharField('Estado', max_length=4, choices=STATUS_CHOICES)
    operator      = models.CharField('Operador', max_length=100, blank=True)
    corrective_action_taken = models.TextField('Acción correctiva tomada', blank=True)
    lot           = models.ForeignKey('inventory.Lot', null=True, blank=True,
                                       on_delete=models.SET_NULL, verbose_name='Lote relacionado')
    attachment    = models.FileField('Adjunto', upload_to='haccp/', blank=True, null=True)
    notes         = models.TextField('Notas', blank=True)
    created_by    = models.ForeignKey('users.User', on_delete=models.PROTECT)

    class Meta:
        ordering = ['-record_date']
        verbose_name = 'registro HACCP'
        verbose_name_plural = 'registros HACCP'

    def __str__(self):
        return f'{self.ccp} — {self.record_date:%d/%m/%Y %H:%M} — {self.get_status_display()}'


# ── Registros de calidad tipo formulario mensual ──────────────────────────

class QualityFormType(models.Model):
    """
    Define un tipo de formulario de calidad.
    Ej: Registro de temperatura, Revisión de uniforme, Limpieza de equipos,
        Revisión de vehículos, Control de HACCP, etc.
    """
    CATEGORY_CHOICES = [
        ('HACCP',    'HACCP / PCC'),
        ('HYGIENE',  'Higiene personal'),
        ('CLEAN',    'Limpieza y sanitización'),
        ('VEHICLE',  'Vehículos'),
        ('TEMP',     'Control de temperatura'),
        ('PRODUCT',  'Calidad de producto'),
        ('OTHER',    'Otro'),
    ]
    FREQ_CHOICES = [
        ('3xDIA',  '3 veces por día'),
        ('2xDIA',  '2 veces por día'),
        ('DIARIO', 'Diario'),
        ('SEMANAL','Semanal'),
        ('MENSUAL','Mensual'),
    ]

    code        = models.CharField('Código', max_length=20, unique=True)
    name        = models.CharField('Nombre del formulario', max_length=150)
    category    = models.CharField('Categoría', max_length=10,
                                    choices=CATEGORY_CHOICES, default='OTHER')
    frequency   = models.CharField('Frecuencia de llenado', max_length=10,
                                    choices=FREQ_CHOICES, default='DIARIO')
    description = models.TextField('Descripción / instrucciones', blank=True)
    requires_validation = models.BooleanField('Requiere validación', default=True)
    requires_employee   = models.BooleanField('Requiere empleado inspeccionado', default=False,
                                               help_text='Activar para formularios de higiene personal, EPP, etc.')
    validator_role      = models.CharField('Rol del validador', max_length=80,
                                            blank=True, help_text='Ej: Jefe de planta, Supervisor')
    active      = models.BooleanField('Activo', default=True)

    class Meta:
        ordering = ['category', 'name']
        verbose_name = 'tipo de formulario de calidad'
        verbose_name_plural = 'tipos de formularios de calidad'

    def __str__(self):
        return f'{self.code} — {self.name}'


class QualityFormField(models.Model):
    """Column/field definition for a QualityFormType."""
    FIELD_TYPE_CHOICES = [
        ('TEXT',    'Texto libre'),
        ('NUMBER',  'Número'),
        ('YESNO',   'Sí / No'),
        ('SELECT',  'Selección'),
        ('TEMP',    'Temperatura (°C)'),
        ('TIME',    'Hora'),
    ]
    form_type   = models.ForeignKey(QualityFormType, on_delete=models.CASCADE,
                                     related_name='fields')
    order       = models.PositiveIntegerField('Orden', default=10)
    label       = models.CharField('Etiqueta', max_length=100)
    field_type  = models.CharField('Tipo', max_length=10,
                                    choices=FIELD_TYPE_CHOICES, default='TEXT')
    options     = models.CharField('Opciones (separadas por |)', max_length=300, blank=True,
                                    help_text='Solo para tipo Selección. Ej: OK|NOK|N/A')
    required    = models.BooleanField('Obligatorio', default=True)
    min_value   = models.DecimalField('Valor mínimo', max_digits=8, decimal_places=2,
                                       null=True, blank=True)
    max_value   = models.DecimalField('Valor máximo', max_digits=8, decimal_places=2,
                                       null=True, blank=True)

    class Meta:
        ordering = ['form_type', 'order']

    def __str__(self):
        return f'{self.form_type.code} / {self.label}'

    def get_options(self):
        return [o.strip() for o in self.options.split('|') if o.strip()]


class QualityFormRecord(models.Model):
    """
    One filled instance of a QualityFormType.
    One record = one "row" in the monthly sheet (one moment in time).
    """
    STATUS_CHOICES = [
        ('DRAFT',    'Borrador'),
        ('PENDING',  'Pendiente de validación'),
        ('APPROVED', 'Aprobado'),
        ('REJECTED', 'Rechazado — requiere corrección'),
    ]

    form_type   = models.ForeignKey(QualityFormType, on_delete=models.PROTECT,
                                     related_name='records', verbose_name='Tipo de formulario')
    record_date = models.DateField('Fecha', default=timezone.localdate)
    record_time = models.TimeField('Hora', null=True, blank=True)
    shift       = models.CharField('Turno', max_length=20, blank=True,
                                    help_text='Ej: Mañana, Tarde, Noche, Turno 1')
    status      = models.CharField('Estado', max_length=10,
                                    choices=STATUS_CHOICES, default='PENDING')
    notes       = models.TextField('Observaciones generales', blank=True)
    warehouse   = models.ForeignKey('warehouses.Warehouse', null=True, blank=True,
                                     on_delete=models.SET_NULL, verbose_name='Bodega / Centro')
    evidence    = models.FileField('Evidencia (imagen o PDF)', upload_to='quality/evidence/',
                                    null=True, blank=True)
    filled_by   = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                     related_name='quality_records_filled',
                                     verbose_name='Llenado por')
    validated_by= models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                     on_delete=models.SET_NULL,
                                     related_name='quality_records_validated',
                                     verbose_name='Validado por')
    validated_at= models.DateTimeField('Fecha validación', null=True, blank=True)
    created_at  = models.DateTimeField(auto_now_add=True)

    # Optional links
    # Personnel — for hygiene and personal inspection records
    employee    = models.ForeignKey('personnel.Employee', null=True, blank=True,
                                     on_delete=models.SET_NULL,
                                     verbose_name='Empleado inspeccionado',
                                     related_name='quality_records')

    lot         = models.ForeignKey('inventory.Lot', null=True, blank=True,
                                     on_delete=models.SET_NULL, verbose_name='Lote relacionado')
    ccp         = models.ForeignKey('CriticalControlPoint', null=True, blank=True,
                                     on_delete=models.SET_NULL, verbose_name='PCC relacionado')

    class Meta:
        ordering = ['-record_date', '-record_time', '-created_at']
        verbose_name = 'registro de formulario'
        verbose_name_plural = 'registros de formulario'

    def __str__(self):
        return f'{self.form_type.code} | {self.record_date} | {self.filled_by.username}'


class QualityFormAnswer(models.Model):
    """One answer to one field in a QualityFormRecord."""
    record      = models.ForeignKey(QualityFormRecord, on_delete=models.CASCADE,
                                     related_name='answers')
    field       = models.ForeignKey(QualityFormField, on_delete=models.PROTECT)
    value_text  = models.CharField('Valor texto', max_length=500, blank=True)
    value_number= models.DecimalField('Valor numérico', max_digits=10, decimal_places=3,
                                       null=True, blank=True)
    is_out_of_range = models.BooleanField('Fuera de rango', default=False)

    class Meta:
        unique_together = [('record', 'field')]

    def save(self, *args, **kwargs):
        # Auto-detect out-of-range for numeric fields
        if self.value_number is not None:
            f = self.field
            if f.min_value is not None and self.value_number < f.min_value:
                self.is_out_of_range = True
            elif f.max_value is not None and self.value_number > f.max_value:
                self.is_out_of_range = True
            else:
                self.is_out_of_range = False
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.field.label}: {self.value_text or self.value_number}'
