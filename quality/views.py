from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView
from core.mixins import PageTitleMixin
from .models import (LotQualityRecord, QualityControlPoint, QualityAttachment,
                      HACCPProcess, CriticalControlPoint, HACCPRecord)
from .forms import (LotQualityRecordForm, QualityControlPointForm,
                     QualityAttachmentForm, HACCPProcessForm, CCPForm, HACCPRecordForm)
from inventory.models import Lot


class LotQualityRecordListView(LoginRequiredMixin, ListView):
    model = LotQualityRecord
    template_name = 'quality/qualityrecord_list.html'
    paginate_by = 50


    # SELECTION:LotQualityRecordListView
    def get(self, request, *args, **kwargs):
        has_filter = any(request.GET.get(k) for k in ['product', 'status', 'date_from', 'date_to'])
        if 'run' not in request.GET and not has_filter:
            from django.shortcuts import render as _render
            from django.utils import timezone as _tz
            ctx = self._sel_ctx(request)
            ctx['today'] = str(_tz.localdate())
            return _render(request, 'quality/record_selection.html', ctx)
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
        qs = super().get_queryset().select_related('lot__product')
        q      = self.request.GET.get('q', '')
        status = self.request.GET.get('status', '')
        if q:
            qs = qs.filter(
                Q(lot__lot_number__icontains=q) |
                Q(lot__product__internal_code__icontains=q) |
                Q(lot__product__name__icontains=q) |
                Q(result__icontains=q)
            )
        if status:
            qs = qs.filter(status=status)
        return qs.order_by('-inspection_date', '-id')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['status_choices'] = LotQualityRecord.STATUS_CHOICES
        ctx['q']      = self.request.GET.get('q', '')
        ctx['status'] = self.request.GET.get('status', '')
        return ctx


class LotQualityRecordCreateView(LoginRequiredMixin, PageTitleMixin, CreateView):
    model = LotQualityRecord
    form_class = LotQualityRecordForm
    template_name = 'quality/qualityrecord_form.html'

    def get_success_url(self):
        return reverse_lazy('quality:record-detail', kwargs={'pk': self.object.pk})

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f'Registro de calidad creado para lote {self.object.lot}.')
        return response


class LotQualityRecordUpdateView(LoginRequiredMixin, PageTitleMixin, UpdateView):
    model = LotQualityRecord
    form_class = LotQualityRecordForm
    template_name = 'quality/qualityrecord_form.html'

    def get_success_url(self):
        return reverse_lazy('quality:record-detail', kwargs={'pk': self.object.pk})


def qualityrecord_detail(request, pk):
    record = get_object_or_404(LotQualityRecord, pk=pk)
    point_form  = QualityControlPointForm()
    attach_form = QualityAttachmentForm()

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'add_point':
            point_form = QualityControlPointForm(request.POST)
            if point_form.is_valid():
                pt = point_form.save(commit=False)
                pt.quality_record = record
                pt.save()
                messages.success(request, f'Punto de control "{pt.name}" agregado.')
                return redirect('quality:record-detail', pk=pk)

        elif action == 'delete_point':
            QualityControlPoint.objects.filter(
                pk=request.POST.get('point_id'), quality_record=record
            ).delete()
            return redirect('quality:record-detail', pk=pk)

        elif action == 'change_status':
            new_status = request.POST.get('new_status')
            if new_status in dict(LotQualityRecord.STATUS_CHOICES):
                record.status = new_status
                record.save(update_fields=['status'])
                messages.success(request, f'Estado actualizado a: {record.get_status_display()}')
            return redirect('quality:record-detail', pk=pk)

        elif action == 'upload_file':
            attach_form = QualityAttachmentForm(request.POST, request.FILES)
            if attach_form.is_valid():
                att = attach_form.save(commit=False)
                att.quality_record = record
                att.save()
                messages.success(request, 'Adjunto guardado.')
            return redirect('quality:record-detail', pk=pk)

        elif action == 'delete_attachment':
            QualityAttachment.objects.filter(
                pk=request.POST.get('att_id'), quality_record=record
            ).delete()
            return redirect('quality:record-detail', pk=pk)

    return render(request, 'quality/qualityrecord_detail.html', {
        'object':      record,
        'point_form':  point_form,
        'attach_form': attach_form,
        'attachments': record.attachments.all(),
        'points':      record.control_points.all(),
    })


# ── HACCP ────────────────────────────────────────────────────────────────


class HACCPProcessListView(LoginRequiredMixin, ListView):
    model = HACCPProcess
    template_name = 'quality/haccp_process_list.html'


class HACCPProcessCreateView(LoginRequiredMixin, PageTitleMixin, CreateView):
    model = HACCPProcess
    form_class = HACCPProcessForm
    template_name = 'common/form.html'
    success_url = reverse_lazy('quality:haccp_list')


class HACCPProcessUpdateView(LoginRequiredMixin, PageTitleMixin, UpdateView):
    model = HACCPProcess
    form_class = HACCPProcessForm
    template_name = 'common/form.html'
    success_url = reverse_lazy('quality:haccp_list')


def haccp_process_detail(request, pk):
    process = get_object_or_404(HACCPProcess, pk=pk)
    ccp_form = CCPForm()
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'add_ccp':
            ccp_form = CCPForm(request.POST)
            if ccp_form.is_valid():
                ccp = ccp_form.save(commit=False)
                ccp.process = process
                ccp.save()
                messages.success(request, f'PCC {ccp.number} agregado.')
                return redirect('quality:haccp_detail', pk=pk)
        elif action == 'delete_ccp':
            CriticalControlPoint.objects.filter(pk=request.POST.get('ccp_id'), process=process).delete()
            return redirect('quality:haccp_detail', pk=pk)
    return render(request, 'quality/haccp_process_detail.html', {
        'object': process, 'ccp_form': ccp_form,
    })


class HACCPRecordListView(LoginRequiredMixin, ListView):
    model = HACCPRecord
    template_name = 'quality/haccp_records.html'
    paginate_by = 50

    def get_queryset(self):
        qs = super().get_queryset().select_related('ccp__process', 'created_by')
        status = self.request.GET.get('status', '')
        proc   = self.request.GET.get('process', '')
        if status: qs = qs.filter(status=status)
        if proc:   qs = qs.filter(ccp__process_id=proc)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['processes']   = HACCPProcess.objects.filter(active=True)
        ctx['status_choices'] = HACCPRecord.STATUS_CHOICES
        ctx['status'] = self.request.GET.get('status', '')
        ctx['process'] = self.request.GET.get('process', '')
        return ctx


def haccp_record_create(request):
    ccp_id = request.GET.get('ccp')
    form = HACCPRecordForm(initial={'ccp': ccp_id} if ccp_id else {})
    if request.method == 'POST':
        form = HACCPRecordForm(request.POST, request.FILES)
        if form.is_valid():
            record = form.save(commit=False)
            record.created_by = request.user
            record.save()
            messages.success(request, f'Registro HACCP guardado: {record.get_status_display()}')
            if record.status == 'FAIL':
                messages.warning(request, '⚠ Valor fuera de límite crítico. Verifique la acción correctiva.')
            return redirect('quality:haccp_records')
    return render(request, 'quality/haccp_record_form.html', {'form': form})


# ── Quality Forms (monthly sheet style) ──────────────────────────────────
from .models import QualityFormType, QualityFormField, QualityFormRecord, QualityFormAnswer
from django.utils import timezone as tz


class QualityFormTypeListView(LoginRequiredMixin, ListView):
    model = QualityFormType
    template_name = 'quality/form_type_list.html'
    queryset = QualityFormType.objects.filter(active=True).prefetch_related('fields')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['pending_count'] = QualityFormRecord.objects.filter(status='PENDING').count()
        return ctx


def quality_form_fill(request, form_type_pk):
    ft = get_object_or_404(QualityFormType, pk=form_type_pk, active=True)
    fields = ft.fields.order_by('order')
    from warehouses.models import Warehouse as WH
    from personnel.models import Employee
    warehouses = WH.objects.filter(active=True).order_by('code')
    employees  = Employee.objects.filter(active=True).select_related('warehouse').order_by('last_name')
    if request.method == 'POST':
        wh_id   = request.POST.get('warehouse', '').strip()
        emp_id  = request.POST.get('employee', '').strip()
        record = QualityFormRecord.objects.create(
            form_type   = ft,
            record_date = request.POST.get('record_date') or tz.localdate(),
            record_time = request.POST.get('record_time') or None,
            shift       = request.POST.get('shift', ''),
            notes       = request.POST.get('notes', ''),
            status      = 'PENDING' if ft.requires_validation else 'APPROVED',
            filled_by   = request.user,
            warehouse_id= wh_id if wh_id else None,
            employee_id = emp_id if emp_id else None,
            evidence    = request.FILES.get('evidence'),
        )
        for field in fields:
            raw = request.POST.get(f'field_{field.pk}', '').strip()
            val_text = raw; val_num = None
            if field.field_type in ('NUMBER', 'TEMP') and raw:
                try: val_num = float(raw); val_text = ''
                except ValueError: pass
            QualityFormAnswer.objects.create(
                record=record, field=field,
                value_text=val_text, value_number=val_num,
            )
        if ft.requires_validation:
            messages.success(request, '✓ Registro guardado — pendiente de validación.')
        else:
            messages.success(request, '✓ Registro guardado y aprobado automáticamente.')
        return redirect('quality:form_records', form_type_pk=form_type_pk)
    return render(request, 'quality/form_fill.html', {
        'form_type': ft, 'fields': fields,
        'today': str(tz.localdate()),
        'now_time': tz.now().strftime('%H:%M'),
        'warehouses': warehouses,
        'employees':  employees,
    })


def quality_form_records(request, form_type_pk):
    ft = get_object_or_404(QualityFormType, pk=form_type_pk)
    year   = request.GET.get('year',  str(tz.localdate().year))
    month  = request.GET.get('month', '')
    status = request.GET.get('status', '')
    qs = QualityFormRecord.objects.filter(form_type=ft)\
        .select_related('filled_by', 'validated_by')\
        .prefetch_related('answers__field')\
        .order_by('-record_date', '-record_time')
    warehouse_id = request.GET.get('warehouse', '')
    if year:         qs = qs.filter(record_date__year=year)
    if month:        qs = qs.filter(record_date__month=month)
    if status:       qs = qs.filter(status=status)
    if warehouse_id: qs = qs.filter(warehouse_id=warehouse_id)
    fields = ft.fields.order_by('order')
    from warehouses.models import Warehouse as WH
    return render(request, 'quality/form_records.html', {
        'form_type': ft, 'records': qs[:200], 'fields': fields,
        'year': year, 'month': month, 'status': status,
        'warehouse_id': warehouse_id,
        'warehouses': WH.objects.filter(active=True).order_by('code'),
        'years': range(tz.localdate().year - 1, tz.localdate().year + 2),
        'months': range(1, 13),
        'status_choices': QualityFormRecord.STATUS_CHOICES,
    })


def quality_form_validate(request, record_pk):
    record = get_object_or_404(QualityFormRecord, pk=record_pk)
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'approve':
            record.status = 'APPROVED'; record.validated_by = request.user
            record.validated_at = tz.now()
            record.save(update_fields=['status','validated_by','validated_at'])
            messages.success(request, f'Registro aprobado.')
        elif action == 'reject':
            reason = request.POST.get('reject_reason','')
            record.status = 'REJECTED'; record.validated_by = request.user
            record.validated_at = tz.now()
            if reason: record.notes += f'\n[Rechazado: {reason}]'
            record.save(update_fields=['status','notes','validated_by','validated_at'])
            messages.warning(request, 'Registro rechazado.')
        return redirect('quality:pending_validation')
    return render(request, 'quality/form_validate.html', {'record': record,
        'answers': record.answers.select_related('field').order_by('field__order')})


class PendingValidationView(LoginRequiredMixin, ListView):
    model = QualityFormRecord
    template_name = 'quality/pending_validation.html'
    paginate_by = 50

    def get_queryset(self):
        qs = QualityFormRecord.objects.filter(status='PENDING')\
            .select_related('form_type','filled_by').order_by('record_date','record_time')
        cat = self.request.GET.get('category','')
        ft  = self.request.GET.get('form_type','')
        if cat: qs = qs.filter(form_type__category=cat)
        if ft:  qs = qs.filter(form_type_id=ft)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['form_types'] = QualityFormType.objects.filter(active=True, requires_validation=True)
        ctx['categories'] = QualityFormType.CATEGORY_CHOICES
        ctx['cat'] = self.request.GET.get('category','')
        ctx['ft']  = self.request.GET.get('form_type','')
        return ctx
