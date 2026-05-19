"""PP Services — business logic for production orders."""
from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from inventory.models import InventoryMovement, MovementType, StockBalance, Lot
from inventory.services import apply_movement
from .models import (ProductionOrder, ProductionOrderComponent,
                     ProductionConfirmation, ProductionConfirmationLine)


@transaction.atomic
def release_order(order, user):
    """COR1 → liberar orden: generar lista de componentes requeridos."""
    if order.status != 'CREATED':
        raise ValueError(f'La orden {order.number} no está en estado Creada.')
    reqs = order.get_component_requirements()
    # Create component reservation records
    order.components.all().delete()
    for req in reqs:
        ProductionOrderComponent.objects.create(
            order=order,
            component=req['component'],
            qty_planned=req['qty_needed'],
            unit=req['unit'],
            storage=req['storage'],
        )
    order.status = 'RELEASED'
    order.actual_start = timezone.localdate()
    order.save(update_fields=['status', 'actual_start'])
    return order


@transaction.atomic
def confirm_goods_issue(confirmation, user):
    """COR6N — confirmar consumo de MP: genera mov. 261 por cada línea."""
    if confirmation.posted:
        raise ValueError('Esta confirmación ya fue contabilizada.')
    mt = MovementType.objects.get(code='261')
    from inventory.models import NumberSequence
    shared_doc = str(NumberSequence.next_value('material_document', start=5000000001))

    for line in confirmation.lines.select_related('component', 'lot', 'warehouse', 'storage', 'location', 'unit'):
        # Convert quantity to product base unit if different
        qty_to_move = line.quantity
        if line.unit_id != line.component.unit_id:
            from catalog.models import UnitConversion
            converted = UnitConversion.convert(line.quantity, line.unit, line.component.unit)
            if converted is not None:
                qty_to_move = converted
            # else keep original (no conversion found — units match or manual)
        mov = InventoryMovement(
            movement_type=mt,
            product=line.component,
            lot=line.lot,
            warehouse_from=line.warehouse,
            storage_from=line.storage,
            location_from=line.location,
            quantity=qty_to_move,
            unit_cost=line.lot.product.current_price,
            reference=confirmation.order.number,
            notes=f'Consumo OP {confirmation.order.number}',
            created_by=user,
        )
        mov.production_order = confirmation.order
        apply_movement(user, mov, shared_doc_number=shared_doc)
        # Update component issued qty
        comp = ProductionOrderComponent.objects.filter(
            order=confirmation.order, component=line.component
        ).first()
        if comp:
            comp.qty_issued += line.quantity
            comp.save(update_fields=['qty_issued'])

    confirmation.posted = True
    confirmation.save(update_fields=['posted'])

    # Update order status
    order = confirmation.order
    if order.status in ('RELEASED',):
        order.status = 'PARTIAL'
        order.save(update_fields=['status'])
    return confirmation


@transaction.atomic
def post_goods_receipt(order, lot_number, expiry_date, qty, storage, location, user):
    """CORT — notificar entrada de PT: genera mov. 105."""
    if order.status not in ('RELEASED', 'PARTIAL', 'CONFIRMED'):
        raise ValueError(f'La orden {order.number} no está en estado válido para notificar.')
    mt = MovementType.objects.get(code='105')
    lot, _ = Lot.objects.get_or_create(
        product=order.product,
        lot_number=lot_number,
        defaults={
            'status': 'AVAILABLE',
            'expiry_date': expiry_date if expiry_date else None,
        }
    )
    # location is required in StockBalance — get generic location of storage
    if location is None and storage is not None:
        from warehouses.models import Location
        location = (
            Location.objects.filter(storage=storage, is_generic=True, active=True).first()
            or Location.objects.filter(storage=storage, active=True).first()
        )
    if location is None:
        raise ValueError(
            f'El almacén {storage} no tiene ubicaciones. '
            'Crea al menos una ubicación genérica antes de notificar.'
        )
    mov = InventoryMovement(
        movement_type=mt,
        product=order.product,
        lot=lot,
        warehouse_to=order.warehouse,
        storage_to=storage,
        location_to=location,
        quantity=qty,
        unit_cost=order.product.standard_cost or order.product.moving_avg_price or 0,
        reference=order.number,
        notes=f'Notificación PT OP {order.number}',
        created_by=user,
    )
    apply_movement(user, mov)
    order.produced_qty += qty
    if order.produced_qty >= order.target_qty:
        order.status = 'CONFIRMED'
        order.actual_end = timezone.localdate()
        order.save(update_fields=['produced_qty', 'status', 'actual_end'])
    else:
        order.save(update_fields=['produced_qty'])
    return mov


def check_stock_availability(order):
    """Verify stock is available for all components. Returns list of issues."""
    issues = []
    reqs = order.get_component_requirements()
    for req in reqs:
        from inventory.models import StockBalance
        available = StockBalance.objects.filter(
            product=req['component'],
            lot__status='AVAILABLE',
            quantity__gt=0,
        )
        if req['storage']:
            available = available.filter(storage=req['storage'])
        total = sum(b.quantity for b in available)
        if total < req['qty_needed']:
            issues.append({
                'component': req['component'],
                'needed':    req['qty_needed'],
                'available': total,
                'shortage':  req['qty_needed'] - total,
                'unit':      req['unit'],
            })
    return issues
