"""MIGO — Registro de movimientos de mercancías (SAP-style)"""
from decimal import Decimal
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views import View
from django.db import transaction
from django.utils import timezone

from inventory.models import InventoryMovement, MovementType, Lot, StockBalance, NumberSequence
from inventory.services import apply_movement
from catalog.models import Product
from warehouses.models import Warehouse, Storage, Location
from purchase_orders.models import PurchaseOrder, PurchaseOrderLine
from transfers.models import Transfer, TransferLine

MIGO_TRANSACTIONS = [
    ('101_po',       '📥 Entrada de mercancías — Orden de compra'),
    ('107_transfer', '📥 Recepción de traslado — Pedido de traslado'),
    ('201_free',     '📤 Salida de mercancías — Libre'),
    ('101_free',     '📦 Entrada de inventario — Libre (sin referencia)'),
    ('311_sloc',     '🔄 Traslado entre almacenes (mismo centro)'),
    ('122_return',   '↩ Devolución a proveedor'),
    ('storno',       '🔁 Storno — Anular documento de material'),
]


class MigoView(LoginRequiredMixin, View):
    template_name = 'inventory/migo.html'

    def get(self, request):
        if request.GET.get('txn') == 'storno':
            return render(request, 'inventory/migo_storno.html', {
                'doc_num': request.GET.get('doc', ''),
                'movements': [], 'error': '',
                'today': str(timezone.localdate()),
            })
        return render(request, self.template_name, {
            'step': 1,
            'transactions': MIGO_TRANSACTIONS,
            'warehouses':   Warehouse.objects.filter(active=True).order_by('code'),
            'pre_txn':     request.GET.get('txn', ''),
            'pre_ref_num': request.GET.get('ref_num', ''),
        })

    def post(self, request):
        action = request.POST.get('action', '')
        if action == 'load_po':       return self._load_po(request)
        if action == 'load_transfer': return self._load_transfer(request)
        if action == 'load_free':     return self._load_free(request)
        if action == 'load_sloc':     return self._load_sloc(request)
        if action == 'load_storno':   return self._load_storno(request)
        if action == 'load_so':       return self._load_so(request)
        if action == 'load_return':   return self._load_return(request)
        if action == 'post_storno':   return self._post_storno(request)
        if action == 'post_so':       return self._post_so(request)
        if action == 'post_document': return self._post_document(request)
        return redirect('inventory:migo')

    # ── Step 2 loaders ───────────────────────────────────────────────────

    def _load_po(self, request, override_mv_code=None):
        po_number = request.POST.get('po_number', '').strip()
        try:
            po = PurchaseOrder.objects.select_related('supplier', 'warehouse').get(number=po_number)
        except PurchaseOrder.DoesNotExist:
            messages.error(request, f'OC "{po_number}" no encontrada.')
            return redirect('inventory:migo')
        if po.status in ('RECEIVED', 'CANCELLED'):
            messages.warning(request, f'OC {po_number} está en estado {po.get_status_display()}.')
            return redirect('inventory:migo')

        lines = []
        for line in po.lines.select_related('product__unit').all():
            # Apply overdelivery tolerance
            max_qty = line.quantity_ordered * (1 + Decimal(str(line.order.lines.model._meta.get_field)) if False
                       else Decimal('1.10'))  # default 10%
            pending = line.quantity_ordered - line.quantity_received
            if pending > 0:
                lines.append({
                    'line_obj':      line,
                    'product':       line.product,
                    'qty_suggested': float(pending),
                    'qty_ordered':   float(line.quantity_ordered),
                    'qty_received':  float(line.quantity_received),
                    'unit_cost':     float(line.unit_price),
                    'ref_line_id':   line.pk,
                    'mv_code':       '101',
                    'wh_to_id':      po.warehouse_id,
                    'wh_to_code':    po.warehouse.code,
                })
        if not lines:
            messages.warning(request, f'OC {po_number} no tiene posiciones pendientes.')
            return redirect('inventory:migo')

        return render(request, self.template_name, {
            'step': 2, 'txn': '101_po',
            'txn_label': 'Entrada de mercancías — Orden de compra',
            'ref_type': 'po', 'ref_num': po_number, 'ref_obj': po,
            'lines': lines,
            'warehouses': Warehouse.objects.filter(active=True).order_by('code'),
            'today': str(timezone.localdate()),
        })

    def _load_transfer(self, request):
        tr_number = request.POST.get('transfer_number', '').strip()
        try:
            tr = Transfer.objects.select_related('warehouse_from', 'warehouse_to').get(number=tr_number)
        except Transfer.DoesNotExist:
            messages.error(request, f'Traslado "{tr_number}" no encontrado.')
            return redirect('inventory:migo')
        if tr.status not in ('DISPATCHED', 'PARTIAL'):
            messages.error(request, f'El traslado {tr_number} está en estado "{tr.get_status_display()}".')
            return redirect('inventory:migo')

        lines = []
        for line in tr.lines.select_related('product__unit', 'lot',
                                             'storage_from', 'location_from',
                                             'storage_to', 'location_to').all():
            pending = float(line.quantity_dispatched) - float(line.quantity_received)
            if pending > 0:
                # Get unit_cost from stock balance (not required to enter manually)
                from inventory.models import StockBalance as _SB
                sb_cost = _SB.objects.filter(
                    product=line.product, lot=line.lot,
                    warehouse=tr.warehouse_from
                ).values_list('unit_cost', flat=True).first() or line.unit_cost
                lines.append({
                    'line_obj':         line,
                    'product':          line.product,
                    'lot':              line.lot,
                    'qty_suggested':    pending,
                    'qty_dispatched':   float(line.quantity_dispatched),
                    'qty_received':     float(line.quantity_received),
                    'unit_cost':        float(sb_cost),
                    'ref_line_id':      line.pk,
                    'mv_code':          '107',
                    'wh_from_id':       tr.warehouse_from_id,
                    'wh_from_code':     tr.warehouse_from.code,
                    'wh_to_id':         tr.warehouse_to_id,
                    'wh_to_code':       tr.warehouse_to.code,
                    'storage_to_id':    line.storage_to_id,
                    'location_to_id':   line.location_to_id,
                    'storage_to_code':  line.storage_to.code,
                    'location_to_code': line.location_to.code,
                })
        if not lines:
            messages.warning(request, f'Traslado {tr_number} sin posiciones pendientes.')
            return redirect('inventory:migo')

        return render(request, self.template_name, {
            'step': 2, 'txn': '107_transfer',
            'txn_label': 'Recepción de traslado',
            'ref_type': 'transfer', 'ref_num': tr_number, 'ref_obj': tr,
            'lines': lines,
            'warehouses': Warehouse.objects.filter(active=True).order_by('code'),
            'today': str(timezone.localdate()),
        })

    def _load_free(self, request):
        txn = request.POST.get('txn', '101_free')
        return render(request, self.template_name, {
            'step': 2, 'txn': txn,
            'txn_label': dict(MIGO_TRANSACTIONS).get(txn, 'Movimiento libre'),
            'ref_type': 'free', 'ref_num': '', 'lines': [], 'free_mode': True,
            'warehouses': Warehouse.objects.filter(active=True).order_by('code'),
            'movement_types': MovementType.objects.filter(active=True).order_by('code'),
            'today': str(timezone.localdate()),
        })

    # ── Step 2b: Loaders for additional transactions ─────────────────────

    def _load_sloc(self, request):
        """311 — Traslado libre entre almacenes del mismo centro."""
        return render(request, self.template_name, {
            'step': 2, 'txn': '311_sloc',
            'txn_label': '🔄 Traslado entre almacenes',
            'ref_type': 'free', 'ref_num': '', 'lines': [],
            'free_mode': True, 'sloc_mode': True,
            'warehouses': Warehouse.objects.filter(active=True).order_by('code'),
            'movement_types': MovementType.objects.filter(
                code='311', active=True
            ) or MovementType.objects.filter(nature='INT', active=True).order_by('code'),
            'today': str(timezone.localdate()),
        })

    def _load_so(self, request):
        """601 — Salida por pedido de venta."""
        from sales.models import SalesOrder
        so_number = request.POST.get('so_number', '').strip()
        so = None; lines = []; error = ''
        if so_number:
            try:
                so = SalesOrder.objects.select_related('customer','warehouse').get(number=so_number)
                if so.status not in ('DRAFT','CONFIRMED'):
                    error = f'Pedido {so_number} no está en estado válido para despachar.'
                    so = None
                else:
                    for line in so.lines.select_related('product__unit').all():
                        pending = float(line.quantity_ordered - line.quantity_dispatched)
                        if pending > 0:
                            lines.append({
                                'product': line.product,
                                'qty_suggested': pending,
                                'unit_cost': float(line.product.moving_avg_price or line.product.standard_cost or 0),
                                'so_line_id': line.pk,
                            })
            except SalesOrder.DoesNotExist:
                error = f'Pedido de venta {so_number} no encontrado.'
        return render(request, self.template_name, {
            'step': 2, 'txn': '601_so', 'txn_label': 'Salida por pedido de venta',
            'ref_type': 'so', 'ref_num': so_number, 'ref_obj': so,
            'lines': lines, 'error': error, 'free_mode': True,
            'warehouses': Warehouse.objects.filter(active=True).order_by('code'),
            'today': str(timezone.localdate()),
        })

    def _load_return(self, request):
        """122 — Devolución a proveedor (misma pantalla que OC)."""
        return self._load_po(request)

    def _load_storno(self, request):
        """Storno step 2 — show document movements before reversal."""
        doc_num = request.POST.get('doc_num', '').strip()
        movements = []; error = ''
        if doc_num:
            from inventory.models import InventoryMovement
            movements = list(
                InventoryMovement.objects.filter(material_document_number=doc_num)
                .select_related('product__unit','lot','warehouse_from','warehouse_to',
                                'storage_from','storage_to','movement_type')
                .order_by('id')
            )
            if not movements:
                error = f'No se encontró el documento de material "{doc_num}".'
        return render(request, 'inventory/migo_storno.html', {
            'doc_num': doc_num, 'movements': movements, 'error': error,
            'today': str(timezone.localdate()),
        })

    def _post_storno(self, request):
        """Execute storno — reverse all movements of a material document."""
        from inventory.models import InventoryMovement, NumberSequence
        from inventory.services import apply_movement
        doc_num = request.POST.get('doc_num', '').strip()
        reason  = request.POST.get('reason', '').strip() or 'Storno manual'
        if not doc_num:
            messages.error(request, 'Número de documento requerido.')
            return redirect('inventory:migo')
        movements = list(
            InventoryMovement.objects.filter(material_document_number=doc_num)
            .select_related('product','lot','movement_type',
                            'warehouse_from','warehouse_to',
                            'storage_from','storage_to',
                            'location_from','location_to')
        )
        if not movements:
            messages.error(request, f'Documento {doc_num} no encontrado.')
            return redirect('inventory:migo')
        storno_doc = str(NumberSequence.next_value('material_document', start=5000000001))
        reversed_count = 0; errors = []
        for mov in movements:
            nat = mov.movement_type.nature
            rev_codes = {'IN':['201'],'OUT':['102'],'TR':['312']}.get(nat, ['102'])
            rev_mt = None
            for code in rev_codes:
                rev_mt = MovementType.objects.filter(code=code, active=True).first()
                if rev_mt: break
            if not rev_mt:
                errors.append(f'Sin movimiento inverso para {mov.movement_type.code}')
                continue
            rev = InventoryMovement(
                movement_type=rev_mt, product=mov.product, lot=mov.lot,
                warehouse_from=mov.warehouse_to, storage_from=mov.storage_to,
                location_from=mov.location_to,
                warehouse_to=mov.warehouse_from, storage_to=mov.storage_from,
                location_to=mov.location_from,
                quantity=mov.quantity, unit_cost=mov.unit_cost,
                reference=doc_num, notes=f'Storno {doc_num}: {reason}',
                created_by=request.user,
            )
            try:
                apply_movement(request.user, rev, shared_doc_number=storno_doc)
                reversed_count += 1
            except Exception as e:
                errors.append(f'{mov.product.internal_code}: {e}')
        if reversed_count:
            messages.success(request, f'✓ Storno {storno_doc}: {reversed_count} movimiento(s) reversado(s).')
        if errors:
            messages.warning(request, f'Errores: {"; ".join(errors)}')
        return redirect('inventory:migo')

    def _post_so(self, request):
        """Post 601 — salida por pedido de venta."""
        from sales.models import SalesOrder, SalesOrderLine
        from inventory.models import NumberSequence
        so_number = request.POST.get('ref_num', '').strip()
        try:
            so = SalesOrder.objects.get(number=so_number)
        except SalesOrder.DoesNotExist:
            messages.error(request, f'Pedido {so_number} no encontrado.')
            return redirect('inventory:migo')
        mt = MovementType.objects.filter(code='601', active=True).first()
        if not mt:
            mt = MovementType.objects.filter(code='201', active=True).first()
        if not mt:
            messages.error(request, 'Clase de movimiento 601 no configurada. Ejecuta seed_movement_types.')
            return redirect('inventory:migo')
        from inventory.services import apply_movement
        from inventory.models import InventoryMovement, Lot
        shared_doc = str(NumberSequence.next_value('material_document', start=5000000001))
        posted = 0; errors = []
        # Read posted lines
        indices = sorted({k.split('_')[2] for k in request.POST
                          if k.startswith('line_') and '_qty' in k and k.split('_')[2].isdigit()}, key=int)
        for idx in indices:
            prod_id  = request.POST.get(f'line_{idx}_prod','').strip()
            lot_id   = request.POST.get(f'line_{idx}_lot','').strip()
            wh_id    = request.POST.get(f'line_{idx}_wh','').strip()
            st_id    = request.POST.get(f'line_{idx}_st','').strip()
            loc_id   = request.POST.get(f'line_{idx}_loc','').strip()
            qty_str  = request.POST.get(f'line_{idx}_qty','').strip()
            cost_str = request.POST.get(f'line_{idx}_cost','0').strip()
            if not prod_id or not lot_id or not qty_str: continue
            try:
                qty = Decimal(qty_str)
                if qty <= 0: continue
                from warehouses.models import Location as WLoc
                loc = WLoc.objects.filter(pk=loc_id).first() if loc_id else None
                if not loc and st_id:
                    from warehouses.models import Storage as WSt
                    st = WSt.objects.filter(pk=st_id).first()
                    if st: loc = WLoc.objects.filter(storage=st, is_generic=True).first() or WLoc.objects.filter(storage=st).first()
                mov = InventoryMovement(
                    movement_type=mt, product_id=prod_id,
                    lot=Lot.objects.get(pk=lot_id),
                    warehouse_from_id=wh_id or None,
                    storage_from_id=st_id or None,
                    location_from=loc,
                    quantity=qty, unit_cost=Decimal(cost_str) if cost_str else 0,
                    reference=so_number, notes=f'Despacho PV {so_number}',
                    created_by=request.user,
                )
                apply_movement(request.user, mov, shared_doc_number=shared_doc)
                # Update dispatched qty on SO line
                so_line_id = request.POST.get(f'line_{idx}_so_line','')
                if so_line_id:
                    from django.db.models import F as _F
                    SalesOrderLine.objects.filter(pk=so_line_id).update(
                        quantity_dispatched=_F('quantity_dispatched') + qty)
                posted += 1
            except Exception as e:
                errors.append(str(e))
        if posted:
            so.status = 'CONFIRMED'; so.save(update_fields=['status'])
            messages.success(request, f'✓ {posted} posición(es) despachada(s). Documento: {shared_doc}')
        if errors:
            messages.warning(request, f'Errores: {"; ".join(errors)}')
        return redirect('inventory:migo')

    # ── Step 3: Post ─────────────────────────────────────────────────────

    @transaction.atomic
    def _post_document(self, request):
        ref_type     = request.POST.get('ref_type', 'free')
        ref_num      = request.POST.get('ref_num', '')
        posting_date = request.POST.get('posting_date') or str(timezone.localdate())
        doc_date     = request.POST.get('document_date') or posting_date
        header_note  = request.POST.get('header_note', '')
        header_ref   = request.POST.get('header_ref', ref_num)
        invoice_file = request.FILES.get('invoice_file')

        movements_created = []
        errors = []

        # Generate ONE material document number shared across all lines of this posting
        from inventory.models import NumberSequence
        shared_doc = str(NumberSequence.next_value('material_document', start=5000000001))

        indices = sorted(
            {k.split('_')[-1] for k in request.POST if k.startswith('line_product_')},
            key=lambda x: int(x) if x.isdigit() else 0,
        )

        for idx in indices:
            qty_str = request.POST.get(f'line_qty_{idx}', '').strip()
            if not qty_str:
                continue
            try:
                qty = Decimal(qty_str)
                if qty <= 0:
                    continue

                product_id   = request.POST.get(f'line_product_{idx}')
                lot_id       = request.POST.get(f'line_lot_{idx}', '')
                lot_number   = request.POST.get(f'line_lot_number_{idx}', '').strip()
                prod_date_raw= request.POST.get(f'line_prod_date_{idx}', '').strip()
                expiry_raw   = request.POST.get(f'line_expiry_{idx}', '').strip()
                mv_code      = request.POST.get(f'line_mvtype_{idx}', '101')
                wh_to_id     = request.POST.get(f'line_wh_to_{idx}', '')
                st_to_id     = request.POST.get(f'line_storage_to_{idx}', '')
                loc_to_id    = request.POST.get(f'line_location_to_{idx}', '')
                wh_from_id   = request.POST.get(f'line_wh_from_{idx}', '')
                st_from_id   = request.POST.get(f'line_storage_from_{idx}', '')
                loc_from_id  = request.POST.get(f'line_location_from_{idx}', '')
                unit_cost    = Decimal(request.POST.get(f'line_cost_{idx}') or '0')
                invoice_num  = request.POST.get(f'line_invoice_{idx}', '')
                ref_line_id  = request.POST.get(f'line_ref_id_{idx}', '')

                product  = Product.objects.get(pk=product_id)
                mv_type  = MovementType.objects.get(code=mv_code)

                # Resolve lot — create if new
                if lot_id:
                    lot = Lot.objects.get(pk=lot_id)
                elif lot_number:
                    expiry = expiry_raw or '9999-12-31'
                    prod_date = prod_date_raw or None
                    lot, _ = Lot.objects.get_or_create(
                        product=product, lot_number=lot_number,
                        defaults={
                            'expiry_date': expiry,
                            'production_date': prod_date,
                        }
                    )
                    # If lot already existed, update production_date if provided
                    if not _ and prod_date_raw and not lot.production_date:
                        lot.production_date = prod_date_raw
                        lot.save(update_fields=['production_date'])
                else:
                    auto_n = f"AUTO-{timezone.localdate():%Y%m%d}"
                    lot, _ = Lot.objects.get_or_create(
                        product=product, lot_number=auto_n,
                        defaults={'expiry_date': '9999-12-31'}
                    )

                # Assign supplier to lot if from PO
                if ref_type == 'po' and ref_num and not lot.supplier_id:
                    try:
                        po_obj = PurchaseOrder.objects.get(number=ref_num)
                        lot.supplier = po_obj.supplier
                        lot.save(update_fields=['supplier'])
                    except PurchaseOrder.DoesNotExist:
                        pass

                mov = InventoryMovement(
                    movement_type  = mv_type,
                    product        = product,
                    lot            = lot,
                    posting_date   = posting_date,
                    document_date  = doc_date,
                    quantity       = qty,
                    unit_cost      = unit_cost,
                    reference      = header_ref or ref_num,
                    invoice_number = invoice_num,
                    notes          = header_note,
                    created_by     = request.user,
                )

                if wh_to_id:  mov.warehouse_to  = Warehouse.objects.get(pk=wh_to_id)
                if st_to_id:  mov.storage_to    = Storage.objects.get(pk=st_to_id)
                if loc_to_id: mov.location_to   = Location.objects.get(pk=loc_to_id)
                if wh_from_id:  mov.warehouse_from = Warehouse.objects.get(pk=wh_from_id)
                if st_from_id:  mov.storage_from   = Storage.objects.get(pk=st_from_id)
                if loc_from_id: mov.location_from  = Location.objects.get(pk=loc_from_id)

                if ref_type == 'po' and ref_num:
                    try:
                        po_ref = PurchaseOrder.objects.get(number=ref_num)
                        mov.supplier = po_ref.supplier
                        mov.purchase_order = po_ref
                    except PurchaseOrder.DoesNotExist:
                        pass
                elif ref_type == 'transfer' and ref_num:
                    try:
                        from transfers.models import Transfer as TransferModel
                        mov.transfer_order = TransferModel.objects.get(number=ref_num)
                    except Exception:
                        pass

                # Save invoice file on first movement of the document
                if invoice_file and not mov.invoice_file:
                    mov.invoice_file = invoice_file

                apply_movement(request.user, mov, shared_doc_number=shared_doc)
                movements_created.append(mov)

                # ── Update reference document ─────────────────────────────
                if ref_type == 'po' and ref_line_id:
                    try:
                        po_line = PurchaseOrderLine.objects.get(pk=ref_line_id)
                        # FIX: use Decimal, not float
                        po_line.quantity_received += qty
                        po_line.save(update_fields=['quantity_received'])
                        po = po_line.order
                        lines_qs = po.lines.all()
                        total_ord = sum(l.quantity_ordered  for l in lines_qs)
                        total_rec = sum(l.quantity_received for l in lines_qs)
                        if total_rec >= total_ord:
                            po.status = 'RECEIVED'
                        elif total_rec > 0:
                            po.status = 'PARTIAL'
                        po.save(update_fields=['status'])
                    except Exception as e:
                        errors.append(f'Pos {idx}: error actualizando OC: {e}')

                elif ref_type == 'transfer' and ref_line_id:
                    try:
                        tr_line = TransferLine.objects.get(pk=ref_line_id)
                        tr_line.quantity_received += qty
                        tr_line.save(update_fields=['quantity_received'])
                        tr = tr_line.transfer
                        lines_qs = tr.lines.all()
                        total_req  = sum(l.quantity_requested for l in lines_qs)
                        total_recv = sum(l.quantity_received  for l in lines_qs)
                        tr.status = 'RECEIVED' if total_recv >= total_req else 'PARTIAL'
                        tr.received_by = request.user
                        tr.received_at = timezone.now()
                        tr.save(update_fields=['status', 'received_by', 'received_at'])
                    except Exception as e:
                        errors.append(f'Pos {idx}: error actualizando traslado: {e}')

            except Exception as e:
                errors.append(f'Posición {idx}: {e}')

        for err in errors:
            messages.error(request, err)

        if movements_created:
            nums = ', '.join(m.material_document_number for m in movements_created)
            messages.success(request,
                f'✓ {len(movements_created)} movimiento(s) contabilizado(s). '
                f'Doc. material: {nums}')
            if ref_type == 'po' and ref_num and not errors:
                try:
                    po = PurchaseOrder.objects.get(number=ref_num)
                    return redirect('purchase_orders:po_detail', pk=po.pk)
                except PurchaseOrder.DoesNotExist:
                    pass
        return redirect('inventory:migo')


def migo_get_storages(request):
    wh_id = request.GET.get('warehouse_id')
    data = list(Storage.objects.filter(warehouse_id=wh_id, active=True).values('id', 'code', 'name'))
    return JsonResponse({'storages': data})

def migo_get_locations(request):
    st_id = request.GET.get('storage_id')
    data = list(Location.objects.filter(storage_id=st_id, active=True).values('id', 'code'))
    return JsonResponse({'locations': data})

def migo_get_lots(request):
    prod_id = request.GET.get('product_id')
    data = list(
        Lot.objects.filter(product_id=prod_id, status__in=['AVAILABLE'])
        .values('id', 'lot_number', 'expiry_date', 'status')
        .order_by('expiry_date')
    )
    return JsonResponse({'lots': [{**d, 'expiry_date': str(d['expiry_date'])} for d in data]})


# ── Smart AJAX helpers (replace old ones) ────────────────────────────────
# These are the v2 endpoints with stock-aware filtering

def migo_get_storages_v2(request):
    """
    Storages for a warehouse.
    For OUT/INT movements with a known product: only storages that have stock.
    For IN movements: all active storages.
    """
    wh_id   = request.GET.get('wh')
    prod_id = request.GET.get('product')
    nature  = request.GET.get('nature', 'IN')   # IN | OUT | INT

    if prod_id and nature in ('OUT', 'INT'):
        from inventory.models import StockBalance as SB
        ids = SB.objects.filter(
            warehouse_id=wh_id, product_id=prod_id,
            quantity__gt=0, lot__status='AVAILABLE'
        ).values_list('storage_id', flat=True).distinct()
        rows = list(Storage.objects.filter(id__in=ids, active=True)
                    .values('id', 'code', 'name').order_by('code'))
    else:
        rows = list(Storage.objects.filter(warehouse_id=wh_id, active=True)
                    .values('id', 'code', 'name').order_by('code'))
    return JsonResponse({'storages': rows})


def migo_get_locations_v2(request):
    """
    Locations for a storage.
    For OUT/INT: only locations with stock for the given product.
    """
    st_id   = request.GET.get('storage')
    prod_id = request.GET.get('product')
    nature  = request.GET.get('nature', 'IN')

    if prod_id and nature in ('OUT', 'INT'):
        from inventory.models import StockBalance as SB
        ids = SB.objects.filter(
            storage_id=st_id, product_id=prod_id,
            quantity__gt=0, lot__status='AVAILABLE'
        ).values_list('location_id', flat=True).distinct()
        rows = list(Location.objects.filter(id__in=ids, active=True)
                    .values('id', 'code').order_by('code'))
    else:
        rows = list(Location.objects.filter(storage_id=st_id, active=True)
                    .values('id', 'code').order_by('code'))
    return JsonResponse({'locations': rows})


def migo_get_lots_v2(request):
    """
    Lots for a product, filtered by warehouse/storage/location.
    For OUT/INT: only lots with available stock — returns qty + unit_cost.
    For IN: only lot number input needed (no stock filter).
    """
    from inventory.models import StockBalance as SB
    prod_id = request.GET.get('product')
    wh_id   = request.GET.get('wh')
    st_id   = request.GET.get('storage')
    loc_id  = request.GET.get('location')
    nature  = request.GET.get('nature', 'IN')

    if not prod_id:
        return JsonResponse({'lots': []})

    if nature in ('OUT', 'INT'):
        qs = SB.objects.filter(
            product_id=prod_id, quantity__gt=0, lot__status='AVAILABLE'
        ).select_related('lot')
        if wh_id:  qs = qs.filter(warehouse_id=wh_id)
        if st_id:  qs = qs.filter(storage_id=st_id)
        if loc_id: qs = qs.filter(location_id=loc_id)
        qs = qs.order_by('lot__expiry_date')
        rows = [{
            'id':        sb.lot_id,
            'lot_number':sb.lot.lot_number,
            'expiry':    str(sb.lot.expiry_date),
            'qty':       float(sb.quantity),
            'unit_cost': float(sb.unit_cost),
        } for sb in qs]
    else:
        # IN movement — show all lots for this product (to pick an existing one or type new)
        rows = [{
            'id':        lot.id,
            'lot_number':lot.lot_number,
            'expiry':    str(lot.expiry_date),
            'qty':       None,
            'unit_cost': float(lot.product.moving_avg_price or lot.product.standard_cost or 0),
        } for lot in Lot.objects.filter(product_id=prod_id).order_by('-id')[:30]]
    return JsonResponse({'lots': rows})
