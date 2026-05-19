from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from core.mixins import PageTitleMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DetailView
from .models import PurchaseOrder, PurchaseOrderLine, POReceipt, POReceiptLine
from .forms import PurchaseOrderForm, PurchaseOrderLineForm, POReceiptForm
from .services import receive_po


class POListView(LoginRequiredMixin, ListView):
    model = PurchaseOrder
    template_name = 'purchase_orders/po_list.html'
    paginate_by = 50


    # SELECTION:POListView
    def get(self, request, *args, **kwargs):
        has_filter = any(request.GET.get(k) for k in ['supplier', 'status', 'warehouse', 'date_from', 'date_to'])
        if 'run' not in request.GET and not has_filter:
            from django.shortcuts import render as _render
            from django.utils import timezone as _tz
            ctx = self._sel_ctx(request)
            ctx['today'] = str(_tz.localdate())
            return _render(request, 'purchase_orders/po_selection.html', ctx)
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
        qs = super().get_queryset().select_related('supplier', 'warehouse')
        q = self.request.GET.get('q')
        if q:
            qs = qs.filter(number__icontains=q) | qs.filter(supplier__name__icontains=q)
        status = self.request.GET.get('status')
        if status:
            qs = qs.filter(status=status)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['status_choices'] = PurchaseOrder.STATUS_CHOICES
        ctx['q'] = self.request.GET.get('q', '')
        ctx['status_filter'] = self.request.GET.get('status', '')
        return ctx


class POCreateView(LoginRequiredMixin, PageTitleMixin, CreateView):
    model = PurchaseOrder
    form_class = PurchaseOrderForm
    template_name = 'purchase_orders/po_form.html'
    success_url = reverse_lazy('purchase_orders:po_list')

    def form_valid(self, form):
        self.object = form.save(commit=False)
        self.object.created_by = self.request.user
        self.object.save()
        messages.success(self.request, f'OC {self.object.number} creada.')
        return redirect('purchase_orders:po_detail', pk=self.object.pk)


class POUpdateView(LoginRequiredMixin, PageTitleMixin, UpdateView):
    model = PurchaseOrder
    form_class = PurchaseOrderForm
    template_name = 'purchase_orders/po_form.html'
    success_url = reverse_lazy('purchase_orders:po_list')


def po_detail(request, pk):
    po = get_object_or_404(PurchaseOrder, pk=pk)
    line_form = PurchaseOrderLineForm()

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'add_line' and po.status == 'DRAFT':
            line_form = PurchaseOrderLineForm(request.POST)
            product_id = request.POST.get('product')
            if not product_id:
                messages.error(request, 'Debes seleccionar un material.')
            elif line_form.is_valid():
                from catalog.models import Product as CatProduct
                line = line_form.save(commit=False)
                line.order   = po
                line.product = CatProduct.objects.get(pk=product_id)
                line.save()
                messages.success(request, 'Línea agregada.')
                return redirect('purchase_orders:po_detail', pk=pk)
        elif action == 'delete_line' and po.status == 'DRAFT':
            line_id = request.POST.get('line_id')
            PurchaseOrderLine.objects.filter(pk=line_id, order=po).delete()
            messages.success(request, 'Línea eliminada.')
            return redirect('purchase_orders:po_detail', pk=pk)
        elif action == 'send' and po.status == 'DRAFT':
            po.status = 'SENT'
            po.save(update_fields=['status'])
            messages.success(request, 'OC enviada al proveedor.')
            return redirect('purchase_orders:po_detail', pk=pk)
        elif action == 'cancel' and po.status in ('DRAFT', 'SENT'):
            po.status = 'CANCELLED'
            po.save(update_fields=['status'])
            messages.warning(request, 'OC anulada.')
            return redirect('purchase_orders:po_list')

    return render(request, 'purchase_orders/po_detail.html', {
        'object': po,
        'line_form': line_form,
    })
