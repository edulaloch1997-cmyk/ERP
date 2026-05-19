from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView
from core.mixins import PageTitleMixin
from .models import Transfer, TransferLine
from .forms import TransferForm, TransferLineForm
from .services import dispatch_transfer, receive_transfer
from inventory.models import StockBalance
from catalog.models import Product


class TransferListView(LoginRequiredMixin, ListView):
    model = Transfer
    template_name = 'transfers/transfer_list.html'
    paginate_by = 50


    # SELECTION:TransferListView
    def get(self, request, *args, **kwargs):
        has_filter = any(request.GET.get(k) for k in ['warehouse_from', 'warehouse_to', 'status', 'date_from', 'date_to'])
        if 'run' not in request.GET and not has_filter:
            from django.shortcuts import render as _render
            from django.utils import timezone as _tz
            ctx = self._sel_ctx(request)
            ctx['today'] = str(_tz.localdate())
            return _render(request, 'transfers/transfer_selection.html', ctx)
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
        qs = super().get_queryset().select_related('warehouse_from', 'warehouse_to', 'created_by')
        q = self.request.GET.get('q', '')
        status = self.request.GET.get('status', '')
        if q:
            qs = qs.filter(Q(number__icontains=q) |
                           Q(warehouse_from__code__icontains=q) |
                           Q(warehouse_to__code__icontains=q))
        if status:
            qs = qs.filter(status=status)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['status_choices'] = Transfer.STATUS_CHOICES
        ctx['q']      = self.request.GET.get('q', '')
        ctx['status'] = self.request.GET.get('status', '')
        return ctx


class TransferCreateView(LoginRequiredMixin, PageTitleMixin, CreateView):
    model = Transfer
    form_class = TransferForm
    template_name = 'transfers/transfer_form.html'

    def form_valid(self, form):
        self.object = form.save(commit=False)
        self.object.created_by = self.request.user
        self.object.save()
        messages.success(self.request, f'Traslado {self.object.number} creado. Ahora agrega las posiciones.')
        return redirect('transfers:transfer_detail', pk=self.object.pk)


def transfer_detail(request, pk):
    transfer = get_object_or_404(Transfer, pk=pk)
    line_form = TransferLineForm(
        warehouse_from=transfer.warehouse_from,
        warehouse_to=transfer.warehouse_to,
    )

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'add_line' and transfer.status == 'DRAFT':
            from catalog.models import Product as CatProduct
            from inventory.models import Lot as ILot
            from warehouses.models import Storage as WSt, Location as WLoc
            from decimal import Decimal, InvalidOperation

            product_id    = request.POST.get('product', '').strip()
            lot_id        = request.POST.get('lot', '').strip()
            storage_from  = request.POST.get('storage_from', '').strip()
            location_from = request.POST.get('location_from', '').strip()
            storage_to    = request.POST.get('storage_to', '').strip()
            location_to   = request.POST.get('location_to', '').strip()
            qty_str       = request.POST.get('quantity_requested', '').strip()
            cost_str      = request.POST.get('unit_cost', '0').strip()

            err = None
            if not product_id:    err = 'Selecciona un producto.'
            elif not lot_id:      err = 'Selecciona un lote.'
            elif not storage_from: err = 'Selecciona almacén origen.'
            elif not location_from: err = 'Selecciona ubicación origen.'
            elif not storage_to:  err = 'Selecciona almacén destino.'
            elif not location_to: err = 'Selecciona ubicación destino.'
            elif not qty_str:     err = 'Ingresa la cantidad.'

            if err:
                messages.error(request, err)
            else:
                try:
                    qty  = Decimal(qty_str)
                    cost = Decimal(cost_str) if cost_str else Decimal('0')
                    from transfers.models import TransferLine
                    TransferLine.objects.create(
                        transfer       = transfer,
                        product        = CatProduct.objects.get(pk=product_id),
                        lot            = ILot.objects.get(pk=lot_id),
                        storage_from   = WSt.objects.get(pk=storage_from),
                        location_from  = WLoc.objects.get(pk=location_from),
                        storage_to     = WSt.objects.get(pk=storage_to),
                        location_to    = WLoc.objects.get(pk=location_to),
                        quantity_requested = qty,
                        unit_cost      = cost,
                    )
                    messages.success(request, 'Posición agregada.')
                    return redirect('transfers:transfer_detail', pk=pk)
                except Exception as e:
                    messages.error(request, f'Error al agregar posición: {e}')

        elif action == 'delete_line' and transfer.status == 'DRAFT':
            TransferLine.objects.filter(pk=request.POST.get('line_id'), transfer=transfer).delete()
            return redirect('transfers:transfer_detail', pk=pk)

        elif action == 'dispatch' and transfer.can_dispatch:
            try:
                dispatch_transfer(transfer, request.user)
                messages.success(request, f'Traslado {transfer.number} despachado correctamente.')
            except Exception as e:
                messages.error(request, f'Error al despachar: {e}')
            return redirect('transfers:transfer_detail', pk=pk)

        elif action == 'receive' and transfer.can_receive:
            # Build quantities dict from POST
            quantities = {}
            for line in transfer.lines.all():
                val = request.POST.get(f'recv_{line.pk}')
                if val:
                    try:
                        quantities[line.pk] = float(val)
                    except ValueError:
                        pass
            try:
                receive_transfer(transfer, request.user, quantities or None)
                messages.success(request, f'Traslado {transfer.number} recibido.')
            except Exception as e:
                messages.error(request, f'Error al recibir: {e}')
            return redirect('transfers:transfer_detail', pk=pk)

        elif action == 'cancel' and transfer.can_cancel:
            transfer.status = 'CANCELLED'
            transfer.save(update_fields=['status'])
            messages.warning(request, 'Traslado anulado.')
            return redirect('transfers:transfer_list')

    # Stock disponible para búsqueda FEFO
    stock_qs = StockBalance.objects.filter(
        warehouse=transfer.warehouse_from, quantity__gt=0, lot__status='AVAILABLE'
    ).select_related('product', 'lot', 'storage', 'location').order_by('lot__expiry_date')[:200]

    from warehouses.models import Location as WLoc
    storages_to   = transfer.warehouse_to.storages.filter(active=True).order_by('code')
    locations_to  = WLoc.objects.filter(
        storage__warehouse=transfer.warehouse_to, active=True
    ).order_by('storage__code', 'code')

    return render(request, 'transfers/transfer_detail.html', {
        'object':       transfer,
        'line_form':    line_form,
        'stock_qs':     stock_qs,
        'storages_to':  storages_to,
        'locations_to': locations_to,
    })


def stock_search_ajax(request):
    """AJAX: returns available stock for a given warehouse as JSON."""
    wh_id = request.GET.get('warehouse')
    q     = request.GET.get('q', '')
    qs = StockBalance.objects.filter(
        warehouse_id=wh_id, quantity__gt=0, lot__status='AVAILABLE'
    ).select_related('product', 'lot', 'storage', 'location')
    if q:
        qs = qs.filter(
            Q(product__internal_code__icontains=q) |
            Q(product__name__icontains=q) |
            Q(lot__lot_number__icontains=q)
        )
    data = [{
        'id':           sb.pk,
        'product_id':   sb.product_id,
        'product_code': sb.product.internal_code,
        'product_name': sb.product.name,
        'lot_id':       sb.lot_id,
        'lot_number':   sb.lot.lot_number,
        'expiry_date':  str(sb.lot.expiry_date),
        'storage_id':   sb.storage_id,
        'storage_code': sb.storage.code,
        'location_id':  sb.location_id,
        'location_code':sb.location.code,
        'quantity':     float(sb.quantity),
        'unit_cost':    float(sb.unit_cost),
    } for sb in qs[:50]]
    return JsonResponse({'results': data})
