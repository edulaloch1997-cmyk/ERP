from datetime import date, timedelta
import calendar
from django.conf import settings
from django.db import models
from django.utils import timezone


def _add_months(d, months):
    """Add months to a date using only stdlib — no dateutil needed."""
    month = d.month - 1 + months
    year  = d.year + month // 12
    month = month % 12 + 1
    day   = min(d.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def _apply_freq(d, freq):
    """Advance date by one frequency period."""
    if freq == 'DIA':   return d + timedelta(days=1)
    if freq == 'SEM2':  return d + timedelta(weeks=2)
    if freq == 'MEN':   return _add_months(d, 1)
    if freq == 'MEN2':  return _add_months(d, 2)
    if freq == 'TRI':   return _add_months(d, 3)
    if freq == 'SEM':   return _add_months(d, 6)
    if freq == 'ANUAL': return _add_months(d, 12)
    return _add_months(d, 1)


class MaintenancePlan(models.Model):
    FREQ_CHOICES = [
        ('DIA',   'Diario'),
        ('SEM2',  'Quincenal'),
        ('MEN',   'Mensual'),
        ('MEN2',  'Bimestral'),
        ('TRI',   'Trimestral'),
        ('SEM',   'Semestral'),
        ('ANUAL', 'Anual'),
    ]
    STATUS_CHOICES = [
        ('ACTIVE',   'Activo'),
        ('PAUSED',   'Pausado'),
        ('CLOSED',   'Cerrado'),
    ]

    asset           = models.ForeignKey('fixed_assets.FixedAsset', on_delete=models.CASCADE,
                                         related_name='maintenance_plans')
    name            = models.CharField('Nombre del plan', max_length=120)
    description     = models.TextField('Descripción / alcance', blank=True)
    frequency       = models.CharField('Frecuencia', max_length=10,
                                        choices=FREQ_CHOICES, default='ANUAL')
    start_date      = models.DateField('Fecha inicio plan', default=date.today)
    end_date        = models.DateField('Fecha fin plan', null=True, blank=True)
    annual_budget   = models.DecimalField('Presupuesto anual', max_digits=16,
                                           decimal_places=2, default=0)
    checklist_required = models.BooleanField('Requiere checklist', default=True)
    checklist_template = models.TextField(
        'Plantilla de checklist', blank=True,
        help_text='Ingresa cada ítem en una línea. Se copiará a cada OT generada.'
    )
    status          = models.CharField('Estado', max_length=10,
                                        choices=STATUS_CHOICES, default='ACTIVE')
    active          = models.BooleanField('Activo', default=True)

    class Meta:
        ordering = ['asset__code', 'name']
        verbose_name = 'plan de mantención'
        verbose_name_plural = 'planes de mantención'

    def __str__(self):
        return f'{self.asset.code} — {self.name} ({self.get_frequency_display()})'

    def generate_work_orders(self, year=None):
        """
        Generate all planned WOs for a given year (default: current year).
        Skips dates already covered by an existing WO from this plan.
        Returns list of created MaintenanceWorkOrder.
        """
        from inventory.models import NumberSequence
        year    = year or date.today().year
        current = date(year, 1, 1)
        end     = date(year, 12, 31)

        # Align to start_date month/day if start_date is in range
        if self.start_date.year == year:
            current = self.start_date
        elif self.start_date < date(year, 1, 1):
            # advance start_date to first occurrence in year
            while current < date(year, 1, 1):
                current = _apply_freq(current, self.frequency)

        existing_dates = set(
            self.work_orders.filter(
                scheduled_date__year=year,
                maintenance_type='PLAN',
            ).values_list('scheduled_date', flat=True)
        )

        created = []
        while current <= end:
            if current not in existing_dates:
                n = NumberSequence.next_value('work_order', start=1)
                wo = MaintenanceWorkOrder.objects.create(
                    asset           = self.asset,
                    plan            = self,
                    code            = f'OT-{n:06d}',
                    maintenance_type= 'PLAN',
                    scheduled_date  = current,
                    status          = 'PEND',
                    description     = self.name,
                    checklist_text  = self.checklist_template,
                )
                created.append(wo)
            current = _apply_freq(current, self.frequency)
        return created


class MaintenanceWorkOrder(models.Model):
    TYPE_CHOICES = [
        ('PLAN',  'Preventiva planificada'),
        ('CORR',  'Correctiva'),
        ('PRED',  'Predictiva'),
        ('MEJ',   'Mejora / modificación'),
        ('INSP',  'Inspección'),
    ]
    STATUS_CHOICES = [
        ('PEND', 'Pendiente'),
        ('PLAN', 'Planificada'),
        ('EXEC', 'En ejecución'),
        ('DONE', 'Realizada'),
        ('SKIP', 'Omitida'),
        ('CANC', 'Cancelada'),
    ]

    asset            = models.ForeignKey('fixed_assets.FixedAsset', on_delete=models.CASCADE,
                                          related_name='work_orders')
    plan             = models.ForeignKey(MaintenancePlan, null=True, blank=True,
                                          on_delete=models.SET_NULL, related_name='work_orders')
    code             = models.CharField('Código OT', max_length=30, unique=True)
    maintenance_type = models.CharField('Tipo', max_length=6,
                                         choices=TYPE_CHOICES, default='PLAN')
    scheduled_date   = models.DateField('Fecha programada', null=True, blank=True)
    executed_date    = models.DateField('Fecha ejecución', null=True, blank=True)
    status           = models.CharField('Estado', max_length=6,
                                         choices=STATUS_CHOICES, default='PEND')
    estimated_cost   = models.DecimalField('Costo estimado', max_digits=16,
                                            decimal_places=2, default=0)
    real_cost        = models.DecimalField('Costo real', max_digits=16,
                                            decimal_places=2, default=0)
    description      = models.TextField('Descripción', blank=True)
    checklist_text   = models.TextField('Checklist', blank=True)
    notes            = models.TextField('Notas de ejecución', blank=True)
    created_by       = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                          on_delete=models.SET_NULL, related_name='work_orders_created')
    created_at       = models.DateTimeField(auto_now_add=True, null=True)

    class Meta:
        ordering = ['scheduled_date', 'code']
        verbose_name = 'orden de trabajo'
        verbose_name_plural = 'órdenes de trabajo'

    def __str__(self):
        return f'{self.code} — {self.asset.code}'

    def mark_done(self, executed_date=None, notes='', real_cost=None):
        """Mark this WO as done. For PLAN type, checks if all plan WOs for the period are done."""
        self.status        = 'DONE'
        self.executed_date = executed_date or date.today()
        if notes: self.notes = notes
        if real_cost is not None: self.real_cost = real_cost
        self.save()
        # Auto-close plan if all WOs are done
        if self.plan:
            self.plan.check_auto_close()

    @property
    def is_overdue(self):
        return (self.scheduled_date and self.scheduled_date < date.today()
                and self.status in ('PEND', 'PLAN', 'EXEC'))


# Monkey-patch plan auto-close after WO definition
def _check_auto_close(self):
    pending = self.work_orders.filter(
        status__in=('PEND', 'PLAN', 'EXEC'),
        maintenance_type='PLAN',
    )
    if not pending.exists() and self.status == 'ACTIVE':
        self.status = 'CLOSED'
        self.save(update_fields=['status'])

MaintenancePlan.check_auto_close = _check_auto_close


class MaintenanceAttachment(models.Model):
    work_order  = models.ForeignKey(MaintenanceWorkOrder, on_delete=models.CASCADE,
                                     related_name='attachments')
    file        = models.FileField('Archivo', upload_to='maintenance/')
    name        = models.CharField('Nombre', max_length=150)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name
