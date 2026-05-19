from django.db import transaction
from django.utils import timezone
from inventory.models import InventoryMovement, MovementType
from inventory.services import apply_movement


@transaction.atomic
def dispatch_transfer(transfer, user):
    mt = MovementType.objects.get(code='641')
    for line in transfer.lines.select_related('product', 'lot', 'storage_from', 'location_from'):
        qty = line.quantity_requested - line.quantity_dispatched
        if qty <= 0:
            continue
        mov = InventoryMovement(
            movement_type=mt,
            product=line.product, lot=line.lot,
            warehouse_from=transfer.warehouse_from,
            storage_from=line.storage_from, location_from=line.location_from,
            quantity=qty, unit_cost=line.unit_cost,
            delivery_note_number=transfer.number,
            reference=transfer.number,
            notes=f'Despacho traslado {transfer.number}',
            created_by=user,
        )
        apply_movement(user, mov)
        line.quantity_dispatched += qty
        line.save(update_fields=['quantity_dispatched'])

    transfer.status       = 'DISPATCHED'
    transfer.dispatched_by = user
    transfer.dispatched_at = timezone.now()
    transfer.save(update_fields=['status', 'dispatched_by', 'dispatched_at'])


@transaction.atomic
def receive_transfer(transfer, user, quantities=None):
    """
    quantities: dict {line_pk: qty} — si None recibe todo lo despachado
    """
    mt = MovementType.objects.get(code='107')
    for line in transfer.lines.select_related('product', 'lot', 'storage_to', 'location_to'):
        qty = quantities.get(line.pk) if quantities else line.quantity_dispatched - line.quantity_received
        if not qty or qty <= 0:
            continue
        mov = InventoryMovement(
            movement_type=mt,
            product=line.product, lot=line.lot,
            warehouse_to=transfer.warehouse_to,
            storage_to=line.storage_to, location_to=line.location_to,
            quantity=qty, unit_cost=line.unit_cost,
            reference=transfer.number,
            notes=f'Recepción traslado {transfer.number}',
            created_by=user,
        )
        apply_movement(user, mov)
        line.quantity_received += qty
        line.save(update_fields=['quantity_received'])

    # Determine new status
    lines = list(transfer.lines.all())
    total_req  = sum(l.quantity_requested for l in lines)
    total_recv = sum(l.quantity_received  for l in lines)
    if total_recv >= total_req:
        transfer.status = 'RECEIVED'
    else:
        transfer.status = 'PARTIAL'
    transfer.received_by = user
    transfer.received_at = timezone.now()
    transfer.save(update_fields=['status', 'received_by', 'received_at'])
