from decimal import Decimal
from django.utils import timezone
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView
from core.mixins import PageTitleMixin
from warehouses.models import Warehouse, Storage, Location
from .models import BOM, BOMLine, ProductionOrder, ProductionConfirmation, ProductionConfirmationLine
from .forms import BOMForm, BOMLineForm, ProductionOrderForm, GoodsReceiptForm
from .services import release_order, confirm_goods_issue, post_goods_receipt, check_stock_availability
from inventory.models import StockBalance, Lot


# ── BOM — CS01/CS02/CS03 ─────────────────────────────────────────────────

class BOMListView(LoginRequiredMixin, ListView):
    model = BOM
    template_name = 'production/bom_list.html'
    paginate_by = 50

    def get_queryset(self):
        qs = super().get_queryset().select_related('product', 'base_unit')
        q = self.request.GET.get('q', '')
        if q:
            qs = qs.filter(Q(code__icontains=q) | Q(product__internal_code__icontains=q) |
                           Q(product__name__icontains=q))
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['q'] = self.request.GET.get('q', '')
        return ctx


class BOMCreateView(LoginRequiredMixin, PageTitleMixin, CreateView):
    model = BOM
    form_class = BOMForm
    template_name = 'production/bom_form.html'

    def form_valid(self, form):
        product_id = self.request.POST.get('product', '').strip()
        if not product_id:
            from django.shortcuts import render as _r
            messages.error(self.request, 'Debes seleccionar un producto terminado.')
            return _r(self.request, self.template_name, {'form': form})
        from catalog.models import Product as CatProduct
        from inventory.models import NumberSequence
        bom = form.save(commit=False)
        bom.product = CatProduct.objects.get(pk=product_id)
        if not bom.code:
            n = NumberSequence.next_value('bom', start=1)
            bom.code = f'BOM-{n:05d}'
        bom.save()
        form.save_m2m()
        self.object = bom
        messages.success(self.request, f'BOM {bom.code} creada.')
        return redirect('production:bom_detail', pk=bom.pk)


class BOMUpdateView(LoginRequiredMixin, PageTitleMixin, UpdateView):
    model = BOM
    form_class = BOMForm
    template_name = 'production/bom_form.html'

    def form_valid(self, form):
        product_id = self.request.POST.get('product', '').strip()
        bom = form.save(commit=False)
        if product_id:
            from catalog.models import Product as CatProduct
            bom.product = CatProduct.objects.get(pk=product_id)
        bom.save()
        form.save_m2m()
        self.object = bom
        messages.success(self.request, f'BOM {bom.code} actualizada.')
        return redirect('production:bom_detail', pk=bom.pk)

    def get_success_url(self):
        return reverse_lazy('production:bom_detail', kwargs={'pk': self.object.pk})


def bom_detail(request, pk):
    bom = get_object_or_404(BOM, pk=pk)
    existing_nums = list(bom.lines.values_list('item_number', flat=True))
    next_num = (max(existing_nums) + 10) if existing_nums else 10
    line_form = BOMLineForm(initial={'item_number': next_num})

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'add_line':
            line_form = BOMLineForm(request.POST)
            component_id = request.POST.get('component')
            if not component_id:
                messages.error(request, 'Debes seleccionar un componente.')
            elif line_form.is_valid():
                from catalog.models import Product as CatProduct
                from warehouses.models import Storage as WSt
                line = line_form.save(commit=False)
                line.bom       = bom
                line.component = CatProduct.objects.get(pk=component_id)
                # Storage for this BOM line (optional — from which storage to consume)
                storage_id = request.POST.get('line_storage', '').strip()
                if storage_id:
                    line.storage = WSt.objects.filter(pk=storage_id).first()
                existing_nums = list(bom.lines.values_list('item_number', flat=True))
                proposed = line.item_number
                if not proposed or proposed in existing_nums:
                    line.item_number = (max(existing_nums) + 10) if existing_nums else 10
                line.save()
                messages.success(request, f'Componente {line.component.internal_code} agregado.')
                return redirect('production:bom_detail', pk=pk)
        elif action == 'delete_line':
            BOMLine.objects.filter(pk=request.POST.get('line_id'), bom=bom).delete()
            return redirect('production:bom_detail', pk=pk)

    from warehouses.models import Storage as WSt
    storages = WSt.objects.filter(
        warehouse=bom.warehouse, active=True
    ).order_by('code') if bom.warehouse else WSt.objects.none()
    return render(request, 'production/bom_detail.html', {
        'object': bom, 'line_form': line_form, 'storages': storages,
    })


# ── Production Orders — COR1/COR2/COR3 ──────────────────────────────────

class ProductionOrderListView(LoginRequiredMixin, ListView):
    """COOISPI — lista de órdenes."""
    model = ProductionOrder
    template_name = 'production/order_list.html'
    paginate_by = 50


    # SELECTION:ProductionOrderListView
    def get(self, request, *args, **kwargs):
        has_filter = any(request.GET.get(k) for k in ['product', 'status', 'date_from', 'date_to'])
        if 'run' not in request.GET and not has_filter:
            from django.shortcuts import render as _render
            from django.utils import timezone as _tz
            ctx = self._sel_ctx(request)
            ctx['today'] = str(_tz.localdate())
            return _render(request, 'production/order_selection.html', ctx)
        return super().get(request, *args, **kwargs)

    def _sel_ctx(self, request):
        from warehouses.models import Warehouse
        from catalog.models import Supplier, AssetType
        from fixed_assets.models import FixedAsset
        from inventory.models import MovementType
        from django.utils import timezone as _tz
        return {
            'warehouses':    Warehouse.objects.filter(active=True).order_by('code'),
            'suppliers':     Supplier.objects.filter(active=True).order_by('name'),
            'asset_types':   AssetType.objects.order_by('name'),
            'assets':        FixedAsset.objects.filter(active=True).order_by('code'),
            'movement_types':MovementType.objects.filter(active=True).order_by('code'),
        }

    def get_queryset(self):
        qs = super().get_queryset().select_related('product', 'bom', 'warehouse', 'created_by')
        q      = self.request.GET.get('q', '')
        status = self.request.GET.get('status', '')
        if q:
            qs = qs.filter(Q(number__icontains=q) | Q(product__internal_code__icontains=q) |
                           Q(product__name__icontains=q))
        if status:
            qs = qs.filter(status=status)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['status_choices'] = ProductionOrder.STATUS_CHOICES
        ctx['q']      = self.request.GET.get('q', '')
        ctx['status'] = self.request.GET.get('status', '')
        return ctx


class ProductionOrderUpdateView(LoginRequiredMixin, PageTitleMixin, UpdateView):
    model         = ProductionOrder
    form_class    = ProductionOrderForm
    template_name = 'production/order_form.html'
    page_title    = 'Editar orden de producción'

    def get_success_url(self):
        return reverse_lazy('production:order_detail', kwargs={'pk': self.object.pk})

    def form_valid(self, form):
        product_id = self.request.POST.get('product', '').strip()
        if product_id:
            from catalog.models import Product as CatProduct
            form.instance.product = CatProduct.objects.get(pk=product_id)
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['is_update'] = True
        return ctx


class ProductionOrderCreateView(LoginRequiredMixin, PageTitleMixin, CreateView):
    """COR1 — Crear orden de fabricación."""
    model = ProductionOrder
    form_class = ProductionOrderForm
    template_name = 'production/order_form.html'

    def form_valid(self, form):
        self.object = form.save(commit=False)
        self.object.created_by = self.request.user
        self.object.save()
        messages.success(self.request, f'Orden {self.object.number} creada.')
        return redirect('production:order_detail', pk=self.object.pk)


def order_detail(request, pk):
    """COR3/COR6N/CORT — detalle y acciones de la orden."""
    order = get_object_or_404(ProductionOrder, pk=pk)
    receipt_form = GoodsReceiptForm(warehouse=order.warehouse)
    stock_issues = []

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'release':
            try:
                release_order(order, request.user)
                messages.success(request, f'Orden {order.number} liberada. Componentes reservados.')
            except Exception as e:
                messages.error(request, str(e))

        elif action == 'check_stock':
            stock_issues = check_stock_availability(order)
            if not stock_issues:
                messages.success(request, '✓ Stock suficiente para todos los componentes.')
            else:
                for issue in stock_issues:
                    messages.warning(request,
                        f'⚠ {issue["component"].internal_code}: necesita {issue["qty_needed"]:.3f}, '
                        f'disponible {issue["available"]:.3f}, falta {issue["shortage"]:.3f} {issue["unit"].code}')

        elif action == 'post_receipt':
            receipt_form = GoodsReceiptForm(request.POST, warehouse=order.warehouse)
            if receipt_form.is_valid():
                cd = receipt_form.cleaned_data
                try:
                    post_goods_receipt(
                        order=order,
                        lot_number=cd['lot_number'],
                        expiry_date=cd.get('expiry_date'),
                        qty=cd['quantity'],
                        storage=cd['storage'],
                        location=cd['location'],
                        user=request.user,
                    )
                    messages.success(request,
                        f'✓ CORT: {cd["quantity"]} {order.unit} de {order.product.internal_code} '
                        f'ingresado al inventario.')
                    return redirect('production:order_detail', pk=pk)
                except Exception as e:
                    messages.error(request, str(e))

        elif action == 'close':
            if order.status in ('CONFIRMED', 'PARTIAL'):
                order.status = 'CLOSED'
                order.actual_end = order.actual_end or timezone.localdate()
                order.save(update_fields=['status', 'actual_end'])
                messages.success(request, f'Orden {order.number} cerrada.')
            return redirect('production:order_detail', pk=pk)

        elif action == 'cancel':
            if order.status in ('CREATED', 'RELEASED'):
                order.status = 'CANCELLED'
                order.save(update_fields=['status'])
                messages.warning(request, f'Orden {order.number} anulada.')
                return redirect('production:order_list')

        return redirect('production:order_detail', pk=pk)

    # Build component stock availability for display
    components = order.components.select_related(
        'component__unit', 'unit', 'storage', 'lot'
    ).all() if order.status != 'CREATED' else []

    return render(request, 'production/order_detail.html', {
        'object':       order,
        'components':   components,
        'receipt_form': receipt_form,
        'stock_issues': stock_issues,
        'confirmations': order.confirmations.prefetch_related('lines').all(),
    })


def order_confirmation(request, pk):
    """COR6N — confirmación de consumo de MP."""
    order = get_object_or_404(ProductionOrder, pk=pk)
    if order.status not in ('RELEASED', 'PARTIAL'):
        messages.error(request, 'La orden debe estar Liberada para confirmar consumos.')
        return redirect('production:order_detail', pk=pk)

    components = order.components.select_related('component__unit', 'storage').all()

    if request.method == 'POST':
        from django.db import transaction
        try:
            with transaction.atomic():
                conf = ProductionConfirmation.objects.create(
                    order=order,
                    confirmation_date=request.POST.get('confirmation_date'),
                    notes=request.POST.get('notes', ''),
                    created_by=request.user,
                )

                # Read dynamic rows: row_N_comp, row_N_lot, row_N_st, row_N_qty
                from inventory.models import Lot as ILot
                from warehouses.models import Warehouse as IWH, Storage as ISt, Location as ILoc
                # Find all row indices submitted
                row_indices = sorted({
                    k.split('_')[1]
                    for k in request.POST
                    if k.startswith('row_') and '_comp' in k and k.split('_')[1].isdigit()
                }, key=int)

                lines_created = 0
                for idx in row_indices:
                    comp_id = request.POST.get(f'row_{idx}_comp', '').strip()
                    lot_id  = request.POST.get(f'row_{idx}_lot', '').strip()
                    st_id   = request.POST.get(f'row_{idx}_st', '').strip()
                    qty_str = request.POST.get(f'row_{idx}_qty', '').strip()
                    unit_id = request.POST.get(f'row_{idx}_unit', '').strip()

                    if not comp_id or not lot_id or not qty_str:
                        continue
                    try:
                        qty = float(qty_str)
                    except ValueError:
                        continue
                    if qty <= 0:
                        continue

                    # Get storage and its generic location
                    storage = ISt.objects.filter(pk=st_id).first() if st_id else None
                    location = None
                    if storage:
                        location = (
                            ILoc.objects.filter(storage=storage, is_generic=True, active=True).first()
                            or ILoc.objects.filter(storage=storage, active=True).first()
                        )

                    # Get warehouse from storage
                    warehouse = storage.warehouse if storage else order.warehouse

                    # Get component
                    comp_obj = order.components.filter(component_id=comp_id).first()
                    unit_obj = comp_obj.unit if comp_obj else order.unit

                    ProductionConfirmationLine.objects.create(
                        confirmation=conf,
                        component_id=comp_id,
                        lot=ILot.objects.get(pk=lot_id),
                        warehouse=warehouse,
                        storage=storage,
                        location=location,
                        quantity=qty,
                        unit=unit_obj,
                    )
                    lines_created += 1

                if lines_created == 0:
                    raise ValueError(
                        'No se registraron líneas de consumo. '
                        'Selecciona bodega → almacén → lote y cantidad para cada componente.'
                    )
                confirm_goods_issue(conf, request.user)

                # ── Auto goods receipt for finished product ──
                from django.utils import timezone as tz
                from warehouses.models import Storage as WStorage
                auto_lot = f"{order.product.internal_code}-{tz.localdate():%Y%m%d}"
                receipt_qty_raw = request.POST.get('receipt_qty', '').strip()
                receipt_qty = Decimal(receipt_qty_raw) if receipt_qty_raw else order.pending_qty
                expiry_date = request.POST.get('receipt_expiry', '').strip() or None
                recv_storage_id = request.POST.get('receipt_storage', '').strip()
                recv_storage = (
                    WStorage.objects.filter(pk=recv_storage_id).first()
                    if recv_storage_id else
                    order.warehouse.storages.filter(active=True).first()
                    if order.warehouse else None
                )
                if recv_storage and receipt_qty > 0:
                    try:
                        post_goods_receipt(
                            order, auto_lot, expiry_date,
                            receipt_qty, recv_storage, None, request.user
                        )
                        messages.success(request,
                            f'✓ OP {order.number}: consumos MP + entrada PT contabilizados. '
                            f'Lote PT: {auto_lot}')
                    except Exception as e_receipt:
                        messages.warning(request,
                            f'Consumos contabilizados. Error entrada PT: {e_receipt}')
                else:
                    messages.success(request, f'COR6N: consumos contabilizados para {order.number}.')
                return redirect('production:order_detail', pk=pk)
        except Exception as e:
            messages.error(request, f'Error: {e}')

    # Get available stock per component for the form
    from warehouses.models import Storage as WSt
    comp_rows = []
    for comp in components:
        # Storages that have stock for this component in the order's warehouse
        storages = list(WSt.objects.filter(
            warehouse=order.warehouse, active=True
        ).order_by('code'))
        # If BOM line specifies a storage, put it first
        if comp.storage:
            storages = [comp.storage] + [s for s in storages if s.pk != comp.storage_id]
        comp_rows.append({'comp': comp, 'comp_storages': storages})

    from warehouses.models import Warehouse as WWH
    warehouses = list(WWH.objects.filter(active=True).order_by('code'))

    from warehouses.models import Storage as WStorage2
    storages_available = list(WStorage2.objects.filter(
        warehouse=order.warehouse, active=True
    ).order_by('code')) if order.warehouse else []

    return render(request, 'production/order_confirmation.html', {
        'object':             order,
        'comp_rows':          comp_rows,
        'warehouses':         warehouses,
        'storages_available': storages_available,
        'today':              str(timezone.localdate()),
    })


def bom_get_product(request):
    """AJAX: get product info when BOM is selected."""
    bom_id = request.GET.get('bom_id')
    try:
        bom = BOM.objects.select_related('product', 'base_unit').get(pk=bom_id)
        return JsonResponse({
            'product_id':   bom.product_id,
            'product_code': bom.product.internal_code,
            'product_name': bom.product.name,
            'base_qty':     float(bom.base_qty),
            'unit_id':      bom.base_unit_id,
            'unit_code':    bom.base_unit.code,
        })
    except BOM.DoesNotExist:
        return JsonResponse({})


# ─────────────────────────────────────────────────────────────────────────────
# PP — Simulador de stock (nueva función)
# ─────────────────────────────────────────────────────────────────────────────

def simulation_view(request):
    """PP-SIMUL — Simular disponibilidad de stock para plan de producción."""
    from production.simulation import simulate_production
    from catalog.models import Product
    from warehouses.models import Warehouse as WH

    # ALL products with at least one active BOM (any type)
    products_with_bom = list(
        Product.objects
        .filter(boms__active=True)
        .distinct()
        .order_by('internal_code')
        .select_related('unit')
    )

    result       = None
    plan_in      = []
    errors       = []
    sim_warehouse = request.POST.get('sim_warehouse', '') or request.GET.get('sim_warehouse', '')

    if request.method == 'POST':
        plan = []
        # Collect all prod_N keys
        indices = sorted(
            {k.split('_')[1] for k in request.POST
             if k.startswith('prod_') and k.split('_')[1].isdigit()},
            key=int
        )
        for idx in indices:
            pid = request.POST.get(f'prod_{idx}', '').strip()
            qty = request.POST.get(f'qty_{idx}',  '').strip()
            if not pid or not qty:
                continue
            try:
                p = Product.objects.get(pk=int(pid))
                q = Decimal(qty)
                if q <= 0:
                    continue
                plan.append({'product': p, 'qty': q})
                plan_in.append({'product': p, 'qty': q,
                                'pid': int(pid), 'qty_str': qty})
            except Exception as e:
                errors.append(str(e))

        if plan:
            wh_id = int(sim_warehouse) if sim_warehouse and sim_warehouse.isdigit() else None
            result = simulate_production(plan, warehouse_id=wh_id)
        elif not errors:
            errors.append('Selecciona al menos un producto con cantidad.')

    warehouses = WH.objects.filter(active=True).order_by('code')
    return render(request, 'production/simulation.html', {
        'products_with_bom': products_with_bom,
        'result':            result,
        'plan_in':           plan_in,
        'errors':            errors,
        'warehouses':        warehouses,
        'sim_warehouse':     sim_warehouse,
    })


# ── BOM multi-level explosion view ──────────────────────────────────────────
def bom_explosion(request, pk):
    """CS11 — Multi-level BOM explosion."""
    from decimal import Decimal, InvalidOperation
    bom  = get_object_or_404(BOM, pk=pk)
    qty_str = request.GET.get('qty', '1')
    try:
        qty = Decimal(qty_str)
        if qty <= 0:
            qty = Decimal('1')
    except InvalidOperation:
        qty = Decimal('1')

    items = bom.explode(qty=qty)

    return render(request, 'production/bom_explosion.html', {
        'bom':   bom,
        'items': items,
        'qty':   qty,
    })


# ── Weekly production simulation ─────────────────────────────────────────────
def production_simulation(request):
    """
    MRP light — simulate if current stock covers a production plan.
    User enters: product + qty for each line.
    System explodes BOMs and compares vs stock.
    """
    from decimal import Decimal, InvalidOperation

    # Build list of products with active BOM (force evaluate to avoid lazy queryset issues)
    products_with_bom = list(BOM.objects
                         .filter(active=True)
                         .select_related('product__unit')
                         .order_by('product__internal_code'))

    results    = None
    plan_lines = []
    grand_ok   = None

    if request.method == 'POST':
        # Collect plan lines from form: product_pk + qty
        indices = sorted(
            {k.split('_')[1] for k in request.POST if k.startswith('prod_')},
            key=lambda x: int(x) if x.isdigit() else 0
        )
        for idx in indices:
            prod_id = request.POST.get(f'prod_{idx}', '').strip()
            qty_str = request.POST.get(f'qty_{idx}',  '').strip()
            if not prod_id or not qty_str:
                continue
            try:
                qty = Decimal(qty_str)
                if qty <= 0:
                    continue
            except InvalidOperation:
                continue
            bom = BOM.objects.filter(product_id=prod_id, active=True).order_by('-version').first()
            if not bom:
                continue
            plan_lines.append({'bom': bom, 'qty': qty, 'product_id': int(prod_id)})

        if not plan_lines:
            messages.warning(request, 'No se encontraron productos con BOM activa. Verifica que el producto seleccionado tenga una BOM activa.')

        if plan_lines:
            # Aggregate requirements across all plan lines
            from decimal import Decimal as D
            from inventory.models import StockBalance
            from django.db.models import Sum as DSum

            combined = {}  # component_pk → {component, unit, qty_needed, via_halbs}
            for pl in plan_lines:
                items = pl['bom'].explode(qty=pl['qty'])
                for item in items:
                    pk = item['component'].pk
                    if pk not in combined:
                        combined[pk] = {
                            'component':  item['component'],
                            'unit':       item['unit'],
                            'qty_needed': D('0'),
                            'via_halbs':  set(),
                        }
                    combined[pk]['qty_needed'] += item['qty_total']
                    if item['via_halb']:
                        combined[pk]['via_halbs'].add(item['via_halb'].name)

            results = []
            for pk, row in combined.items():
                stock_qs = StockBalance.objects.filter(
                    product_id=pk, lot__status='AVAILABLE', quantity__gt=0)
                sim_wh = request.POST.get('sim_warehouse', '').strip()
                if sim_wh:
                    stock_qs = stock_qs.filter(warehouse_id=sim_wh)
                stock_qty = stock_qs.aggregate(t=DSum('quantity'))['t'] or D('0')
                missing   = max(D('0'), row['qty_needed'] - stock_qty)
                results.append({
                    'component':     row['component'],
                    'unit':          row['unit'],
                    'qty_needed':    row['qty_needed'],
                    'qty_available': stock_qty,
                    'qty_missing':   missing,
                    'ok':            missing == 0,
                    'via_halbs':     ', '.join(sorted(row['via_halbs'])) if row['via_halbs'] else '',
                })
            results.sort(key=lambda r: (r['ok'], r['component'].name))
            grand_ok = all(r['ok'] for r in results)

    from warehouses.models import Warehouse as WH
    warehouses = WH.objects.filter(active=True).order_by('code')
    sim_warehouse = request.POST.get('sim_warehouse', '') or request.GET.get('sim_warehouse', '')
    sim_warehouse_name = ''
    if sim_warehouse:
        try:
            sim_warehouse_name = WH.objects.get(pk=sim_warehouse).code
        except Exception:
            sim_warehouse = ''

    return render(request, 'production/simulation.html', {
        'products_with_bom':  products_with_bom,
        'plan_lines':         plan_lines,
        'results':            results,
        'grand_ok':           grand_ok,
        'warehouses':         warehouses,
        'sim_warehouse':      sim_warehouse,
        'sim_warehouse_name': sim_warehouse_name,
    })


def bom_delete(request, pk):
    from .models import BOM
    bom = get_object_or_404(BOM, pk=pk)
    if request.method == 'POST':
        code = bom.code
        bom.delete()
        messages.success(request, f'BOM {code} eliminada.')
        return redirect('production:bom_list')
    return render(request, 'production/bom_confirm_delete.html', {'object': bom})
