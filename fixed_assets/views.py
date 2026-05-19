from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView
from core.mixins import PageTitleMixin
from .models import FixedAsset
from .forms import FixedAssetForm
from catalog.models import AssetType


class FixedAssetListView(LoginRequiredMixin, ListView):
    model = FixedAsset
    template_name = 'fixed_assets/fixedasset_list.html'
    paginate_by = 50


    # SELECTION:FixedAssetListView
    def get(self, request, *args, **kwargs):
        has_filter = any(request.GET.get(k) for k in ['q', 'asset_type', 'status', 'warehouse'])
        if 'run' not in request.GET and not has_filter:
            from django.shortcuts import render as _render
            from django.utils import timezone as _tz
            ctx = self._sel_ctx(request)
            ctx['today'] = str(_tz.localdate())
            return _render(request, 'fixed_assets/asset_selection.html', ctx)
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
        qs = super().get_queryset().select_related('asset_type', 'warehouse')
        q = self.request.GET.get('q', '')
        status = self.request.GET.get('status', '')
        atype  = self.request.GET.get('type', '')
        if q:
            qs = qs.filter(Q(code__icontains=q) | Q(name__icontains=q) |
                           Q(serial_number__icontains=q) | Q(plate__icontains=q))
        if status:
            qs = qs.filter(status=status)
        if atype:
            qs = qs.filter(asset_type_id=atype)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['status_choices'] = FixedAsset.STATUS_CHOICES
        ctx['asset_types']    = AssetType.objects.all().order_by('name')
        ctx['q']      = self.request.GET.get('q', '')
        ctx['status'] = self.request.GET.get('status', '')
        ctx['type']   = self.request.GET.get('type', '')
        return ctx


class FixedAssetCreateView(LoginRequiredMixin, PageTitleMixin, CreateView):
    model = FixedAsset
    form_class = FixedAssetForm
    template_name = 'fixed_assets/fixedasset_form.html'

    def get_success_url(self):
        return reverse_lazy('fixed_assets:detail', kwargs={'pk': self.object.pk})

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f'Activo {self.object.code} creado correctamente.')
        return response


class FixedAssetUpdateView(LoginRequiredMixin, PageTitleMixin, UpdateView):
    model = FixedAsset
    form_class = FixedAssetForm
    template_name = 'fixed_assets/fixedasset_form.html'

    def get_success_url(self):
        return reverse_lazy('fixed_assets:detail', kwargs={'pk': self.object.pk})


def fixedasset_detail(request, pk):
    asset = get_object_or_404(FixedAsset, pk=pk)
    plans = asset.maintenance_plans.all().order_by('-start_date')
    work_orders = asset.work_orders.all().order_by('-scheduled_date')
    total_cost  = work_orders.aggregate(total=Sum('real_cost'))['total'] or 0
    return render(request, 'fixed_assets/fixedasset_detail.html', {
        'object':      asset,
        'plans':       plans,
        'work_orders': work_orders,
        'total_cost':  total_cost,
    })
