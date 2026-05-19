import json
from collections import defaultdict
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from core.mixins import PageTitleMixin
from django.db.models import Q, Sum, Count
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import TemplateView, ListView, CreateView, UpdateView
from .models import MovementType, Lot, InventoryMovement, StockBalance, InventoryDocument
from .forms import MovementTypeForm, LotForm, MovementForm, InventoryDocumentForm
from .services import apply_movement, create_inventory_document_lines, post_inventory_differences, get_fefo_stock, block_expired_lots
from catalog.models import Product, Supplier


class HomeView(LoginRequiredMixin, TemplateView):
    template_name = 'home.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        # Note: block_expired_lots() moved to management command/cron - not called per request
        stock_qs = StockBalance.objects.select_related('warehouse', 'product')
        movement_qs = InventoryMovement.objects.select_related('movement_type', 'warehouse_to', 'warehouse_from')

        ctx['stock_count'] = stock_qs.count()
        ctx['movement_count'] = movement_qs.count()
        ctx['expired_lots'] = Lot.objects.filter(
            status='EXPIRED',
            stockbalance__quantity__gt=0
        ).distinct().count()
        ctx['inventory_docs_open'] = InventoryDocument.objects.exclude(status='POSTED').count()

        stock_by_wh = list(
            stock_qs.values('warehouse__code').annotate(total=Sum('quantity')).order_by('warehouse__code')
        )
        movement_by_type = list(
            movement_qs.values('movement_type__code', 'movement_type__name').annotate(total=Count('id')).order_by('movement_type__code')[:15]
        )
        expiring = list(
            Lot.objects.filter(status__in=['AVAILABLE', 'BLOCKED', 'QUARANTINE'])
            .values('product__name')
            .annotate(total=Count('id'))
            .order_by('-total')[:10]
        )

        wh_series = []
        for row in stock_by_wh:
            wh_series.append({'warehouse': row['warehouse__code'] or 'N/D', 'quantity': float(row['total'] or 0)})

        mv_series = []
        for row in movement_by_type:
            mv_series.append({'code': row['movement_type__code'], 'label': f"{row['movement_type__code']} - {row['movement_type__name']}", 'total': row['total']})

        exp_series = []
        for row in expiring:
            exp_series.append({'product': row['product__name'][:35], 'total': row['total']})

        ctx['dashboard_stock_by_wh'] = json.dumps(wh_series)
        ctx['dashboard_movements_by_type'] = json.dumps(mv_series)
        ctx['dashboard_expiring'] = json.dumps(exp_series)
        return ctx


class MovementTypeListView(LoginRequiredMixin, ListView):
    model = MovementType
    template_name = 'inventory/movement_type_list.html'
    queryset = MovementType.objects.order_by('code')


class MovementTypeCreateView(LoginRequiredMixin, PageTitleMixin, CreateView):
    model = MovementType
    form_class = MovementTypeForm
    template_name = 'common/form.html'
    success_url = reverse_lazy('inventory:movement_type_list')


class MovementTypeUpdateView(LoginRequiredMixin, PageTitleMixin, UpdateView):
    model = MovementType
    form_class = MovementTypeForm
    template_name = 'common/form.html'
    success_url = reverse_lazy('inventory:movement_type_list')


class LotListView(LoginRequiredMixin, ListView):
    model = Lot
    template_name = 'inventory/lot_list.html'
    paginate_by = 100


class LotCreateView(LoginRequiredMixin, PageTitleMixin, CreateView):
    model = Lot
    form_class = LotForm
    template_name = 'common/form.html'
    success_url = reverse_lazy('inventory:lot_list')


class LotUpdateView(LoginRequiredMixin, PageTitleMixin, UpdateView):
    model = Lot
    form_class = LotForm
    template_name = 'common/form.html'
    success_url = reverse_lazy('inventory:lot_list')


class MovementListView(LoginRequiredMixin, ListView):
    model = InventoryMovement
    template_name = 'inventory/movement_list.html'
    paginate_by = 50


    # SELECTION:MovementListView

    # SELECTION:LotListView
    def get(self, request, *args, **kwargs):
        has_filter = any(request.GET.get(k) for k in ['product', 'status', 'supplier', 'expiry_from', 'expiry_to'])
        if 'run' not in request.GET and not has_filter:
            from django.shortcuts import render as _render
            from django.utils import timezone as _tz
            ctx = self._sel_ctx(request)
            ctx['today'] = str(_tz.localdate())
            return _render(request, 'inventory/lot_selection.html', ctx)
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

    def get(self, request, *args, **kwargs):
        has_filter = any(request.GET.get(k) for k in ['warehouse', 'mv_code', 'date_from', 'date_to', 'q'])
        if 'run' not in request.GET and not has_filter:
            from django.shortcuts import render as _render
            from django.utils import timezone as _tz
            ctx = self._sel_ctx(request)
            ctx['today'] = str(_tz.localdate())
            return _render(request, 'inventory/movement_selection.html', ctx)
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
        qs = super().get_queryset().select_related('movement_type', 'product', 'lot', 'supplier').order_by('-created_at')
        q = self.request.GET.get('q')
        if q:
            qs = qs.filter(
                Q(product__name__icontains=q)
                | Q(product__internal_code__icontains=q)
                | Q(lot__lot_number__icontains=q)
                | Q(reference__icontains=q)
                | Q(movement_type__code__icontains=q)
                | Q(material_document_number__icontains=q)
                | Q(invoice_number__icontains=q)
                | Q(delivery_note_number__icontains=q)
            )
        return qs


class MovementCreateView(LoginRequiredMixin, PageTitleMixin, CreateView):
    model = InventoryMovement
    form_class = MovementForm
    template_name = 'inventory/movement_form.html'
    success_url = reverse_lazy('inventory:movement_list')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        movement_types = self.get_form().fields['movement_type'].queryset
        ctx['movement_meta'] = {
            str(mt.pk): {
                'code': mt.code,
                'name': mt.name,
                'legend': mt.legend,
                'nature': mt.nature,
                'requires_supplier': mt.requires_supplier,
                'requires_invoice_number': mt.requires_invoice_number,
                'requires_delivery_note_number': mt.requires_delivery_note_number,
            }
            for mt in movement_types
        }
        ctx['product_lookup'] = Product.objects.order_by('name')[:500]
        ctx['supplier_lookup'] = Supplier.objects.filter(active=True).order_by('name')[:500]
        return ctx

    def form_valid(self, form):
        self.object = form.save(commit=False)
        self.object.created_by = self.request.user
        try:
            apply_movement(self.request.user, self.object)
            messages.success(self.request, f'Movimiento aplicado correctamente. Documento material: {self.object.material_document_number}')
            return redirect(self.success_url)
        except Exception as e:
            form.add_error(None, str(e))
            return self.form_invalid(form)


class StockListView(LoginRequiredMixin, ListView):
    model = StockBalance
    template_name = 'inventory/stock_list.html'
    paginate_by = 100

    def get_queryset(self):
        qs = super().get_queryset().select_related('product', 'lot', 'warehouse', 'storage', 'location').order_by('product__name')
        q = self.request.GET.get('q')
        if q:
            qs = qs.filter(
                Q(product__name__icontains=q)
                | Q(product__internal_code__icontains=q)
                | Q(product__barcode__icontains=q)
                | Q(lot__lot_number__icontains=q)
            )
        return qs


class InventoryDocumentListView(LoginRequiredMixin, ListView):
    model = InventoryDocument
    template_name = 'inventory/inventory_document_list.html'


class InventoryDocumentCreateView(LoginRequiredMixin, PageTitleMixin, CreateView):
    model = InventoryDocument
    form_class = InventoryDocumentForm
    template_name = 'common/form.html'
    success_url = reverse_lazy('inventory:inventory_document_list')

    def form_valid(self, form):
        self.object = form.save(commit=False)
        self.object.created_by = self.request.user
        self.object.save()
        create_inventory_document_lines(self.object)
        messages.success(self.request, 'Documento de inventario creado y stock inmovilizado para conteo.')
        return redirect(self.success_url)


def inventory_document_detail(request, pk):
    doc = get_object_or_404(InventoryDocument, pk=pk)
    if request.method == 'POST':
        for line in doc.lines.all():
            cq = request.POST.get(f'counted_{line.pk}')
            rq = request.POST.get(f'recount_{line.pk}')
            if cq not in [None, '']:
                line.counted_quantity = cq
            if rq not in [None, '']:
                line.recount_quantity = rq
            line.save()
        action = request.POST.get('action')
        if action == 'recount':
            doc.status = 'RECOUNT'
            doc.save(update_fields=['status'])
            messages.info(request, 'Documento marcado para reconteo.')
        elif action == 'counted':
            doc.status = 'COUNTED'
            doc.save(update_fields=['status'])
            messages.success(request, 'Conteo guardado correctamente.')
        elif action == 'post':
            try:
                post_inventory_differences(doc, request.user)
                messages.success(request, 'Diferencias contabilizadas correctamente.')
            except Exception as e:
                messages.error(request, str(e))
        return redirect('inventory:inventory_document_detail', pk=doc.pk)
    return render(request, 'inventory/inventory_document_detail.html', {'object': doc})


def fefo_suggestion(request):
    product_id = request.GET.get('product')
    product = get_object_or_404(Product, pk=product_id)
    balances = get_fefo_stock(product)
    return render(request, 'inventory/fefo_suggestion.html', {'product': product, 'balances': balances})
