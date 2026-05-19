from datetime import date
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q, Count
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView

from core.mixins import PageTitleMixin
from .models import MaintenancePlan, MaintenanceWorkOrder, MaintenanceAttachment
from .forms import MaintenancePlanForm, MaintenanceWorkOrderForm, MaintenanceAttachmentForm
from fixed_assets.models import FixedAsset


class MaintenancePlanListView(LoginRequiredMixin, ListView):
    model = MaintenancePlan
    template_name = 'maintenance/plan_list.html'
    paginate_by = 50


    # SELECTION:MaintenancePlanListView
    def get(self, request, *args, **kwargs):
        has_filter = any(request.GET.get(k) for k in ['q', 'freq', 'status'])
        if 'run' not in request.GET and not has_filter:
            from django.shortcuts import render as _render
            from django.utils import timezone as _tz
            ctx = self._sel_ctx(request)
            ctx['today'] = str(_tz.localdate())
            return _render(request, 'maintenance/plan_selection.html', ctx)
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
        qs = super().get_queryset().select_related('asset')
        q    = self.request.GET.get('q', '')
        freq = self.request.GET.get('freq', '')
        stat = self.request.GET.get('status', '')
        if q:    qs = qs.filter(Q(name__icontains=q) | Q(asset__code__icontains=q))
        if freq: qs = qs.filter(frequency=freq)
        if stat: qs = qs.filter(status=stat)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['freq_choices']   = MaintenancePlan.FREQ_CHOICES
        ctx['status_choices'] = MaintenancePlan.STATUS_CHOICES
        ctx['q']      = self.request.GET.get('q', '')
        ctx['freq']   = self.request.GET.get('freq', '')
        ctx['status'] = self.request.GET.get('status', '')
        return ctx


class MaintenancePlanCreateView(LoginRequiredMixin, PageTitleMixin, CreateView):
    model = MaintenancePlan
    form_class = MaintenancePlanForm
    template_name = 'maintenance/plan_form.html'

    def get_initial(self):
        initial = super().get_initial()
        asset_pk = self.request.GET.get('asset')
        if asset_pk:
            initial['asset'] = asset_pk
        return initial

    def get_success_url(self):
        return reverse_lazy('fixed_assets:detail', kwargs={'pk': self.object.asset_id})

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f'Plan "{self.object.name}" creado.')
        return response


class MaintenancePlanUpdateView(LoginRequiredMixin, PageTitleMixin, UpdateView):
    model = MaintenancePlan
    form_class = MaintenancePlanForm
    template_name = 'maintenance/plan_form.html'

    def get_success_url(self):
        return reverse_lazy('fixed_assets:detail', kwargs={'pk': self.object.asset_id})


def plan_generate_orders(request, pk):
    """Generate planned WOs for a year."""
    plan = get_object_or_404(MaintenancePlan, pk=pk)
    year_raw = request.GET.get('year', '').strip()
    year = int(year_raw) if year_raw.isdigit() else date.today().year
    if request.method == 'POST':
        created = plan.generate_work_orders(year=year)
        messages.success(request,
            f'✓ {len(created)} OT planificadas generadas para {year} del plan "{plan.name}".')
        return redirect('maintenance:plan-list')
    return render(request, 'maintenance/plan_generate.html', {
        'object': plan, 'year': year,
        'years': range(date.today().year, date.today().year + 3),
    })


class WorkOrderListView(LoginRequiredMixin, ListView):
    model = MaintenanceWorkOrder
    template_name = 'maintenance/workorder_list.html'
    paginate_by = 50

    def get(self, request, *args, **kwargs):
        if 'run' not in request.GET and not any(
            request.GET.get(k) for k in ['q','status','type','year','month','asset']
        ):
            from django.shortcuts import render
            from django.utils import timezone
            ctx = {'today': str(timezone.localdate()), **self._selection_context(request)}
            return render(request, 'maintenance/workorder_selection.html', ctx)
        return super().get(request, *args, **kwargs)

    def _selection_context(self, request):
        return {'assets': __import__('fixed_assets.models', fromlist=['FixedAsset']).FixedAsset.objects.filter(active=True).order_by('code'),
            'type_choices': __import__('maintenance.models', fromlist=['MaintenanceWorkOrder']).MaintenanceWorkOrder.TYPE_CHOICES,
            'status_choices': __import__('maintenance.models', fromlist=['MaintenanceWorkOrder']).MaintenanceWorkOrder.STATUS_CHOICES,
            'years': range(date.today().year - 1, date.today().year + 3),
            'months': [(1,'Enero'),(2,'Febrero'),(3,'Marzo'),(4,'Abril'),(5,'Mayo'),(6,'Junio'),(7,'Julio'),(8,'Agosto'),(9,'Septiembre'),(10,'Octubre'),(11,'Noviembre'),(12,'Diciembre')]}

    def get_queryset(self):
        qs = super().get_queryset().select_related('asset', 'plan')
        q      = self.request.GET.get('q', '')
        status = self.request.GET.get('status', '')
        wtype  = self.request.GET.get('type', '')
        year   = self.request.GET.get('year', '')
        month  = self.request.GET.get('month', '')
        asset  = self.request.GET.get('asset', '')
        if q:      qs = qs.filter(Q(code__icontains=q) | Q(asset__code__icontains=q) | Q(asset__name__icontains=q))
        if status: qs = qs.filter(status=status)
        if wtype:  qs = qs.filter(maintenance_type=wtype)
        if year:   qs = qs.filter(scheduled_date__year=year)
        if month:  qs = qs.filter(scheduled_date__month=month)
        if asset:  qs = qs.filter(asset_id=asset)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['status_choices'] = MaintenanceWorkOrder.STATUS_CHOICES
        ctx['type_choices']   = MaintenanceWorkOrder.TYPE_CHOICES
        ctx['assets']         = FixedAsset.objects.filter(active=True).order_by('code')
        ctx['years']          = range(date.today().year - 1, date.today().year + 2)
        for k in ('q', 'status', 'type', 'year', 'month', 'asset'):
            ctx[k] = self.request.GET.get(k, '')
        return ctx


class WorkOrderCreateView(LoginRequiredMixin, PageTitleMixin, CreateView):
    model = MaintenanceWorkOrder
    form_class = MaintenanceWorkOrderForm
    template_name = 'maintenance/workorder_form.html'

    def get_initial(self):
        initial = super().get_initial()
        asset_pk = self.request.GET.get('asset')
        plan_pk  = self.request.GET.get('plan')
        if asset_pk: initial['asset'] = asset_pk
        if plan_pk:  initial['plan']  = plan_pk
        return initial

    def form_valid(self, form):
        wo = form.save(commit=False)
        if not wo.code:
            from inventory.models import NumberSequence
            n = NumberSequence.next_value('work_order', start=1)
            wo.code = f'OT-{n:06d}'
        wo.created_by = self.request.user
        wo.save()
        messages.success(self.request, f'OT {wo.code} creada.')
        return redirect('maintenance:workorder-detail', pk=wo.pk)


class WorkOrderUpdateView(LoginRequiredMixin, PageTitleMixin, UpdateView):
    model = MaintenanceWorkOrder
    form_class = MaintenanceWorkOrderForm
    template_name = 'maintenance/workorder_form.html'

    def get_success_url(self):
        return reverse_lazy('maintenance:workorder-detail', kwargs={'pk': self.object.pk})

    def form_valid(self, form):
        messages.success(self.request, f'OT {self.object.code} actualizada.')
        return super().form_valid(form)


def workorder_detail(request, pk):
    wo = get_object_or_404(MaintenanceWorkOrder, pk=pk)

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'mark_done':
            real_cost = request.POST.get('real_cost') or None
            wo.mark_done(
                executed_date=request.POST.get('executed_date') or date.today(),
                notes=request.POST.get('notes', ''),
                real_cost=float(real_cost) if real_cost else None,
            )
            messages.success(request, f'OT {wo.code} marcada como Realizada.')
            return redirect('maintenance:workorder-detail', pk=pk)
        elif action == 'add_attachment':
            f = request.FILES.get('file')
            name = request.POST.get('name', f.name if f else '')
            if f:
                MaintenanceAttachment.objects.create(work_order=wo, file=f, name=name)
                messages.success(request, 'Adjunto agregado.')
            return redirect('maintenance:workorder-detail', pk=pk)

    return render(request, 'maintenance/workorder_detail.html', {
        'object': wo,
        'today':  date.today().isoformat(),
    })


def gantt_view(request):
    """Gantt chart of planned WOs by asset and month."""
    year  = int(request.GET.get('year', date.today().year))
    asset = request.GET.get('asset', '')
    # Gantt shows ONLY preventive planned WOs (PLAN type)
    # Corrective (CORR), predictive (PRED), etc. are tracked separately
    qs = MaintenanceWorkOrder.objects.filter(
        scheduled_date__year=year,
        maintenance_type='PLAN',
    ).select_related('asset', 'plan').order_by('asset__code', 'scheduled_date')
    if asset:
        qs = qs.filter(asset_id=asset)

    # Group by asset
    gantt = {}
    for wo in qs:
        key = wo.asset.code
        if key not in gantt:
            gantt[key] = {'asset': wo.asset, 'months': {m: [] for m in range(1, 13)}}
        if wo.scheduled_date:
            gantt[key]['months'][wo.scheduled_date.month].append(wo)

    return render(request, 'maintenance/gantt.html', {
        'gantt':  gantt,
        'year':   year,
        'years':  range(date.today().year - 1, date.today().year + 3),
        'assets': FixedAsset.objects.filter(active=True).order_by('code'),
        'asset_filter': asset,
        'months': ['Ene','Feb','Mar','Abr','May','Jun','Jul','Ago','Sep','Oct','Nov','Dic'],
    })
