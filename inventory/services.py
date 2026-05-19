from decimal import Decimal
from django.db import transaction
from django.utils import timezone
from .models import StockBalance, InventoryMovement, Lot, MovementType, InventoryDocumentLine, NumberSequence


def block_expired_lots():
    for lot in Lot.objects.exclude(status__in=['EXPIRED', 'DEPLETED']):
        lot.update_status_by_expiry()


def get_fefo_stock(product, warehouse=None, storage=None, include_blocked=False):
    qs = StockBalance.objects.filter(product=product, quantity__gt=0)
    if not include_blocked:
        qs = qs.filter(lot__status='AVAILABLE')
    else:
        qs = qs.filter(lot__status__in=['AVAILABLE', 'BLOCKED', 'QUARANTINE'])
    qs = qs.select_related('lot', 'location', 'storage', 'warehouse')
    if warehouse:
        qs = qs.filter(warehouse=warehouse)
    if storage:
        qs = qs.filter(storage=storage)
    return qs.order_by('lot__expiry_date', 'id')


@transaction.atomic
def apply_movement(user, movement: InventoryMovement, bypass_count_block=False, shared_doc_number=None):
    block_expired_lots()

    # Permission checks — bypass for superuser
    if not user.is_superuser:
        if not user.can_use_movement_type(movement.movement_type):
            raise ValueError('El usuario no tiene permiso para esta clase de movimiento.')
        if (movement.posting_date != timezone.localdate()
                and not getattr(user, 'can_change_posting_date', False)):
            raise ValueError('El usuario no tiene permiso para modificar la fecha contable.')
        for wh in [w for w in [movement.warehouse_from, movement.warehouse_to] if w]:
            if not user.allowed_warehouses.filter(pk=wh.pk).exists():
                raise ValueError(f'Sin permiso en bodega {wh.code}.')

    # Block expired lots for outbound
    if movement.movement_type.nature in ('OUT', 'INT'):
        if movement.lot.is_expired or movement.lot.status == 'EXPIRED':
            raise ValueError('El lote está vencido — no se puede usar en salidas.')
        # Block BLOCKED/QUARANTINE lots for outbound (except merma/scrapping movements)
        if movement.lot.status in ('BLOCKED', 'QUARANTINE') and movement.movement_type.code not in ('551', '555', '344'):
            raise ValueError(f'El lote {movement.lot.lot_number} está en estado '
                             f'{movement.lot.get_status_display()} y no puede salir del almacén '
                             f'(solo permitido para mermas).')

    qty = Decimal(str(movement.quantity))

    # ── OUT / Internal: debit origin ──────────────────────────────────────
    if movement.movement_type.nature in ('OUT', 'INT') and movement.storage_from:
        try:
            sb = StockBalance.objects.select_for_update().get(
                product=movement.product,
                lot=movement.lot,
                warehouse=movement.warehouse_from,
                storage=movement.storage_from,
                location=movement.location_from,
            )
        except StockBalance.DoesNotExist:
            # Try to find in any location within the storage
            sb = StockBalance.objects.select_for_update().filter(
                product=movement.product,
                lot=movement.lot,
                warehouse=movement.warehouse_from,
                storage=movement.storage_from,
                quantity__gt=0,
            ).order_by('-quantity').first()
            if sb is None:
                raise ValueError(
                    f'Sin stock de {movement.product.internal_code} / '
                    f'lote {movement.lot.lot_number} en {movement.warehouse_from.code}/'
                    f'{movement.storage_from.code}.'
                )
            # Auto-assign location_from from found stock
            movement.location_from = sb.location

        if sb.blocked_for_count and not bypass_count_block:
            raise ValueError('Stock inmovilizado por inventario físico.')
        if sb.quantity < qty:
            raise ValueError(
                f'Stock insuficiente: disponible {sb.quantity}, solicitado {qty} '
                f'({movement.product.internal_code} / lote {movement.lot.lot_number}).'
            )
        sb.quantity -= qty
        if sb.quantity == 0:
            sb.delete()
        else:
            sb.save(update_fields=['quantity'])

    # ── IN / Internal: credit destination ────────────────────────────────
    if movement.movement_type.nature in ('IN', 'INT') and movement.storage_to:
        cost = Decimal(str(movement.unit_cost)) if movement.unit_cost else Decimal('0')
        sb, created = StockBalance.objects.select_for_update().get_or_create(
            product=movement.product,
            lot=movement.lot,
            warehouse=movement.warehouse_to,
            storage=movement.storage_to,
            location=movement.location_to,
            defaults={'quantity': Decimal('0'), 'unit_cost': cost},
        )
        # Update moving average cost
        if not created and cost > 0 and sb.quantity > 0:
            total_val = (sb.quantity * sb.unit_cost) + (qty * cost)
            sb.unit_cost = total_val / (sb.quantity + qty)
        elif cost > 0:
            sb.unit_cost = cost
        sb.quantity += qty
        sb.save(update_fields=['quantity', 'unit_cost'])

        # Update product moving average price (AVCO)
        if cost > 0 and movement.product.price_control == 'V':
            product = movement.product
            all_stock = StockBalance.objects.filter(product=product)
            total_qty = sum(b.quantity for b in all_stock) or Decimal('0')
            if total_qty > 0:
                total_val = sum(b.quantity * b.unit_cost for b in all_stock)
                product.moving_avg_price = total_val / total_qty
                product.last_purchase_price = cost
                product.save(update_fields=['moving_avg_price', 'last_purchase_price'])

    # Assign material document number — shared across all lines of same posting
    if shared_doc_number:
        movement.material_document_number = shared_doc_number
    # else: model.save() will auto-assign via NumberSequence
    movement.save()
    return movement


@transaction.atomic
def post_inventory_differences(document, user):
    """Post counted differences for a physical inventory document."""
    for line in document.lines.filter(posted=False):
        system_qty = line.stock_balance.quantity
        counted_qty = line.recount_quantity if line.recount_quantity is not None else line.counted_quantity
        if counted_qty is None:
            continue
        diff = counted_qty - system_qty
        if diff == 0:
            line.posted = True
            line.save(update_fields=['posted'])
            continue
        if diff > 0:
            mt = MovementType.objects.get(code='701')
        else:
            mt = MovementType.objects.get(code='702')
        sb = line.stock_balance
        mov = InventoryMovement(
            movement_type=mt, product=sb.product, lot=sb.lot,
            warehouse_to=sb.warehouse if diff > 0 else None,
            storage_to=sb.storage if diff > 0 else None,
            location_to=sb.location if diff > 0 else None,
            warehouse_from=sb.warehouse if diff < 0 else None,
            storage_from=sb.storage if diff < 0 else None,
            location_from=sb.location if diff < 0 else None,
            quantity=abs(diff),
            reference=document.number,
            notes=f'Diferencia inventario físico {document.number}',
            created_by=user,
        )
        apply_movement(user, mov, bypass_count_block=True)
        line.posted = True
        line.save(update_fields=['posted'])

    document.status = 'POSTED'
    document.save(update_fields=['status'])

    # Unblock all stock that was locked for this count
    for line in document.lines.select_related('stock_balance').all():
        sb = line.stock_balance
        if sb.blocked_for_count:
            sb.blocked_for_count = False
            sb.save(update_fields=['blocked_for_count'])


@transaction.atomic
def create_inventory_document_lines(document):
    """
    Create InventoryDocumentLine records from current StockBalance for the document's warehouse.
    Blocks the stock for counting.
    """
    from .models import InventoryDocumentLine
    balances = StockBalance.objects.filter(
        warehouse=document.warehouse, quantity__gt=0
    ).select_for_update()
    
    for sb in balances:
        InventoryDocumentLine.objects.get_or_create(
            document=document,
            stock_balance=sb,
            defaults={'counted_quantity': None, 'recount_quantity': None, 'posted': False}
        )
        # Block for counting
        sb.blocked_for_count = True
        sb.save(update_fields=['blocked_for_count'])
