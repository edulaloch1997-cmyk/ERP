from django.db import transaction
from inventory.models import InventoryMovement, MovementType
from inventory.services import apply_movement


@transaction.atomic
def dispatch_sales_order(dispatch, user):
    """Genera movimientos de salida (201) por cada línea de despacho."""
    mt = MovementType.objects.get(code='201')
    for line in dispatch.lines.select_related('order_line__product', 'lot', 'storage', 'location'):
        mov = InventoryMovement(
            movement_type=mt,
            product=line.order_line.product,
            lot=line.lot,
            warehouse_from=dispatch.order.warehouse,
            storage_from=line.storage,
            location_from=line.location,
            quantity=line.quantity,
            delivery_note_number=dispatch.delivery_note_number,
            reference=dispatch.order.number,
            notes=f'Despacho PV {dispatch.order.number}',
            created_by=user,
        )
        apply_movement(user, mov)
        order_line = line.order_line
        order_line.quantity_dispatched += line.quantity
        order_line.save(update_fields=['quantity_dispatched'])

    order = dispatch.order
    order.status = 'DISPATCHED'
    order.save(update_fields=['status'])
    return dispatch
