from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q, Count
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView

from core.mixins import PageTitleMixin
from .models import Warehouse, Storage, Location
from .forms import WarehouseForm, StorageForm, LocationForm, BulkLocationForm
from .services import create_default_layout


# ── Warehouses ─────────────────────────────────────────────────────────────

class WarehouseListView(LoginRequiredMixin, ListView):
    model = Warehouse
    template_name = 'warehouses/warehouse_list.html'

    def get_queryset(self):
        return super().get_queryset().annotate(
            storage_count=Count('storages', distinct=True)
        ).order_by('code')


class WarehouseCreateView(LoginRequiredMixin, PageTitleMixin, CreateView):
    model = Warehouse
    form_class = WarehouseForm
    template_name = 'warehouses/warehouse_form.html'
    success_url = reverse_lazy('warehouses:warehouse_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        if form.cleaned_data.get('auto_create_defaults'):
            create_default_layout(self.object)
            messages.success(self.request,
                f'Bodega {self.object.code} creada con almacenes y ubicaciones base.')
        else:
            messages.success(self.request, f'Bodega {self.object.code} creada.')
        return response


class WarehouseUpdateView(LoginRequiredMixin, PageTitleMixin, UpdateView):
    model = Warehouse
    form_class = WarehouseForm
    template_name = 'warehouses/warehouse_form.html'
    success_url = reverse_lazy('warehouses:warehouse_list')

    def form_valid(self, form):
        messages.success(self.request, f'Bodega {self.object.code} actualizada.')
        return super().form_valid(form)


def warehouse_detail(request, pk):
    """Drill-down: bodega → almacenes → ubicaciones."""
    wh = get_object_or_404(Warehouse, pk=pk)
    storages = wh.storages.annotate(loc_count=Count('locations')).order_by('code')
    return render(request, 'warehouses/warehouse_detail.html', {
        'object':   wh,
        'storages': storages,
    })


# ── Storages ───────────────────────────────────────────────────────────────

class StorageListView(LoginRequiredMixin, ListView):
    model = Storage
    template_name = 'warehouses/storage_list.html'
    paginate_by = 100

    def get_queryset(self):
        qs = super().get_queryset().select_related('warehouse').annotate(
            loc_count=Count('locations')
        ).order_by('warehouse__code', 'code')
        wh = self.request.GET.get('warehouse', '')
        if wh:
            qs = qs.filter(warehouse_id=wh)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['warehouses']   = Warehouse.objects.filter(active=True).order_by('code')
        ctx['warehouse_id'] = self.request.GET.get('warehouse', '')
        return ctx


class StorageCreateView(LoginRequiredMixin, PageTitleMixin, CreateView):
    model = Storage
    form_class = StorageForm
    template_name = 'warehouses/storage_form.html'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        wh_id = self.request.GET.get('warehouse')
        if wh_id:
            try:
                kwargs['warehouse'] = Warehouse.objects.get(pk=wh_id)
            except Warehouse.DoesNotExist:
                pass
        return kwargs

    def get_success_url(self):
        return reverse_lazy('warehouses:warehouse_detail', kwargs={'pk': self.object.warehouse_id})

    def form_valid(self, form):
        response = super().form_valid(form)
        # Auto-create generic location for IM warehouses
        if (form.cleaned_data.get('auto_create_generic_location')
                and self.object.warehouse.management_type == 'IM'):
            Location.objects.get_or_create(
                storage=self.object,
                code='GEN-001',
                defaults={'is_generic': True, 'active': True}
            )
            messages.success(self.request,
                f'Almacén {self.object.code} creado con ubicación genérica GEN-001.')
        else:
            messages.success(self.request, f'Almacén {self.object.code} creado.')
        return response


class StorageUpdateView(LoginRequiredMixin, PageTitleMixin, UpdateView):
    model = Storage
    form_class = StorageForm
    template_name = 'warehouses/storage_form.html'

    def get_success_url(self):
        return reverse_lazy('warehouses:warehouse_detail', kwargs={'pk': self.object.warehouse_id})

    def form_valid(self, form):
        messages.success(self.request, f'Almacén {self.object.code} actualizado.')
        return super().form_valid(form)


# ── Locations ──────────────────────────────────────────────────────────────

class LocationListView(LoginRequiredMixin, ListView):
    model = Location
    template_name = 'warehouses/location_list.html'
    paginate_by = 200

    def get_queryset(self):
        qs = super().get_queryset().select_related('storage__warehouse').order_by(
            'storage__warehouse__code', 'storage__code', 'aisle', 'level', 'position', 'code'
        )
        st = self.request.GET.get('storage', '')
        wh = self.request.GET.get('warehouse', '')
        if st:
            qs = qs.filter(storage_id=st)
        elif wh:
            qs = qs.filter(storage__warehouse_id=wh)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['warehouses']   = Warehouse.objects.filter(active=True).order_by('code')
        ctx['storages']     = Storage.objects.select_related('warehouse').order_by('warehouse__code', 'code')
        ctx['warehouse_id'] = self.request.GET.get('warehouse', '')
        ctx['storage_id']   = self.request.GET.get('storage', '')
        return ctx


class LocationCreateView(LoginRequiredMixin, PageTitleMixin, CreateView):
    model = Location
    form_class = LocationForm
    template_name = 'warehouses/location_form.html'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        st_id = self.request.GET.get('storage')
        if st_id:
            try:
                kwargs['storage'] = Storage.objects.get(pk=st_id)
            except Storage.DoesNotExist:
                pass
        return kwargs

    def get_success_url(self):
        return (reverse_lazy('warehouses:location_list')
                + f'?storage={self.object.storage_id}')

    def form_valid(self, form):
        messages.success(self.request, f'Ubicación {self.object.code} creada.')
        return super().form_valid(form)


class LocationUpdateView(LoginRequiredMixin, PageTitleMixin, UpdateView):
    model = Location
    form_class = LocationForm
    template_name = 'warehouses/location_form.html'

    def get_success_url(self):
        return (reverse_lazy('warehouses:location_list')
                + f'?storage={self.object.storage_id}')

    def form_valid(self, form):
        messages.success(self.request, f'Ubicación {self.object.code} actualizada.')
        return super().form_valid(form)


def bulk_location_create(request):
    """Create a full WMS location grid in one shot."""
    form = BulkLocationForm()
    created_count = 0
    skipped_count = 0

    if request.method == 'POST':
        form = BulkLocationForm(request.POST)
        if form.is_valid():
            storage = form.cleaned_data['storage']
            for code, aisle, level, position in form.get_combinations():
                _, created = Location.objects.get_or_create(
                    storage=storage, code=code,
                    defaults={
                        'aisle':    aisle,
                        'level':    level,
                        'position': position,
                        'active':   True,
                    }
                )
                if created:
                    created_count += 1
                else:
                    skipped_count += 1
            messages.success(request,
                f'✓ {created_count} ubicaciones creadas. '
                f'{skipped_count} ya existían (omitidas).')
            return redirect(
                reverse_lazy('warehouses:location_list')
                + f'?storage={storage.pk}'
            )

    return render(request, 'warehouses/bulk_location_form.html', {
        'form': form,
        'preview': form.get_combinations() if form.is_bound and form.is_valid() else [],
    })
