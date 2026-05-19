"""
Sincroniza todos los contadores de numeración automática con la BD existente.
Útil cuando se insertaron registros directamente sin pasar por el modelo
(p.ej. seed_demo_data), dejando los contadores desincronizados.

Uso:
  python manage.py sync_sequences
"""
import re
from django.core.management.base import BaseCommand
from inventory.models import NumberSequence


def sync(key, queryset, field='number', prefix=''):
    max_val = 0
    for obj in queryset:
        val = getattr(obj, field, '') or ''
        m = re.search(r'(\d+)$', val)
        if m:
            max_val = max(max_val, int(m.group(1)))
    if max_val > 0:
        seq, _ = NumberSequence.objects.get_or_create(
            key=key, defaults={'current_value': 0}
        )
        if seq.current_value < max_val:
            seq.current_value = max_val
            seq.save(update_fields=['current_value'])
            return max_val, True
    return max_val, False


class Command(BaseCommand):
    help = 'Sincroniza contadores de numeración automática con registros existentes en la BD.'

    def handle(self, *args, **options):
        self.stdout.write('Sincronizando contadores...')

        try:
            from purchase_orders.models import PurchaseOrder
            val, updated = sync('purchase_order', PurchaseOrder.objects.all())
            status = f'→ {val:06d} {"(actualizado)" if updated else "(ya OK)"}'
            self.stdout.write(f'  OC (purchase_order): {status}')
        except Exception as e:
            self.stdout.write(f'  OC: error — {e}')

        try:
            from transfers.models import Transfer
            val, updated = sync('transfer', Transfer.objects.all())
            status = f'→ {val:06d} {"(actualizado)" if updated else "(ya OK)"}'
            self.stdout.write(f'  Traslados (transfer): {status}')
        except Exception as e:
            self.stdout.write(f'  Traslados: error — {e}')

        try:
            from production.models import ProductionOrder
            val, updated = sync('production_order', ProductionOrder.objects.all())
            status = f'→ {val:06d} {"(actualizado)" if updated else "(ya OK)"}'
            self.stdout.write(f'  Órdenes producción (production_order): {status}')
        except Exception as e:
            self.stdout.write(f'  Producción: error — {e}')

        try:
            from inventory.models import InventoryMovement
            val, updated = sync('material_document', InventoryMovement.objects.all(),
                                field='material_document_number')
            status = f'→ {val} {"(actualizado)" if updated else "(ya OK)"}'
            self.stdout.write(f'  Documentos material (material_document): {status}')
        except Exception as e:
            self.stdout.write(f'  Documentos material: error — {e}')

        try:
            from maintenance.models import MaintenanceWorkOrder
            val, updated = sync('work_order', MaintenanceWorkOrder.objects.all(), field='code')
            status = f'→ {val:06d} {"(actualizado)" if updated else "(ya OK)"}'
            self.stdout.write(f'  OT mantención (work_order): {status}')
        except Exception as e:
            self.stdout.write(f'  OT mantención: error — {e}')

        # Product codes per type
        try:
            from catalog.models import Product
            import re
            for ptype, prefix in [('MP','MP'),('IN','IN'),('PT','PT'),('SF','SF'),
                                   ('EN','EN'),('SV','SV'),('RE','RE')]:
                max_val = 0
                for p in Product.objects.filter(product_type=ptype):
                    m = re.search(r'(\d+)$', p.internal_code or '')
                    if m: max_val = max(max_val, int(m.group(1)))
                if max_val > 0:
                    from inventory.models import NumberSequence
                    seq, _ = NumberSequence.objects.get_or_create(
                        key=f'product_{prefix}', defaults={'current_value': 0})
                    if seq.current_value < max_val:
                        seq.current_value = max_val
                        seq.save(update_fields=['current_value'])
                        self.stdout.write(f'  Materiales {prefix}: → {max_val:07d} (actualizado)')
        except Exception as e:
            self.stdout.write(f'  Materiales: error — {e}')

        self.stdout.write(self.style.SUCCESS(
            '\n✓ Contadores sincronizados. Ahora puedes crear registros sin conflictos.'
        ))
