from django.db import transaction
from inventory.models import InventoryMovement, MovementType, Lot
from inventory.services import apply_movement


@transaction.atomic
def receive_po(receipt, user):
    """Genera movimientos de inventario (103) por cada línea de recepción."""
    mt = MovementType.objects.get(code='103')
    for line in receipt.lines.select_related('order_line__product', 'lot', 'storage', 'location'):
        mov = InventoryMovement(
            movement_type=mt,
            product=line.order_line.product,
            lot=line.lot,
            supplier=receipt.order.supplier,
            warehouse_to=receipt.order.warehouse,
            storage_to=line.storage,
            location_to=line.location,
            quantity=line.quantity_received,
            unit_cost=line.unit_cost,
            invoice_number=receipt.invoice_number,
            delivery_note_number=receipt.delivery_note,
            reference=receipt.order.number,
            notes=f'Recepción OC {receipt.order.number}',
            created_by=user,
        )
        apply_movement(user, mov)
        # Actualizar cantidad recibida en la línea de OC
        order_line = line.order_line
        order_line.quantity_received += line.quantity_received
        order_line.save(update_fields=['quantity_received'])

    # Actualizar estado de la OC
    order = receipt.order
    lines = order.lines.all()
    total_ordered = sum(l.quantity_ordered for l in lines)
    total_received = sum(l.quantity_received for l in lines)
    if total_received >= total_ordered:
        order.status = 'RECEIVED'
    else:
        order.status = 'PARTIAL'
    order.save(update_fields=['status'])
    return receipt
