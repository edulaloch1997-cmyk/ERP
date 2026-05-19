from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.generic import ListView, CreateView, UpdateView, DetailView
from django.urls import reverse_lazy
from django.utils import timezone
from .models import Employee, EmployeeDocument, EPPDelivery, Department, JobPosition, DOC_TYPE_CHOICES


class PageTitleMixin:
    page_title = ''
    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['page_title'] = self.page_title or getattr(self, 'model', type(self)).__name__
        return ctx


# ── Employee list ──────────────────────────────────────────────────────────
class EmployeeListView(LoginRequiredMixin, ListView):
    model = Employee
    template_name = 'personnel/employee_list.html'
    context_object_name = 'employees'

    def get(self, request, *args, **kwargs):
        # Selection screen
        if 'run' not in request.GET and not any(
            request.GET.get(k) for k in ['q', 'warehouse', 'department', 'status']
        ):
            from warehouses.models import Warehouse
            return render(request, 'personnel/employee_selection.html', {
                'warehouses':   Warehouse.objects.filter(active=True).order_by('code'),
                'departments':  Department.objects.filter(active=True).order_by('name'),
                'status_choices': Employee.STATUS_CHOICES,
            })
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        qs = Employee.objects.select_related('warehouse', 'department', 'position')
        q        = self.request.GET.get('q', '')
        wh       = self.request.GET.get('warehouse', '')
        dept     = self.request.GET.get('department', '')
        status   = self.request.GET.get('status', '')
        if q:      qs = qs.filter(last_name__icontains=q) | qs.filter(first_name__icontains=q) | qs.filter(employee_code__icontains=q) | qs.filter(tax_id__icontains=q)
        if wh:     qs = qs.filter(warehouse_id=wh)
        if dept:   qs = qs.filter(department_id=dept)
        if status: qs = qs.filter(status=status)
        return qs.distinct().order_by('last_name', 'first_name')


# ── Employee detail ────────────────────────────────────────────────────────
def employee_detail(request, pk):
    employee = get_object_or_404(Employee, pk=pk)
    documents = employee.documents.all().order_by('-date')
    epp_deliveries = employee.epp_deliveries.all()

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'upload_doc':
            doc_type = request.POST.get('doc_type', 'OTRO')
            title    = request.POST.get('title', '').strip()
            date_str = request.POST.get('date', '')
            file_obj = request.FILES.get('file')
            if not title or not date_str or not file_obj:
                messages.error(request, 'Completa todos los campos del documento.')
            else:
                EmployeeDocument.objects.create(
                    employee=employee, doc_type=doc_type, title=title,
                    date=date_str, file=file_obj,
                    notes=request.POST.get('notes', ''),
                    uploaded_by=request.user,
                )
                messages.success(request, f'Documento "{title}" cargado.')
            return redirect('personnel:employee_detail', pk=pk)

        elif action == 'delete_doc':
            doc = get_object_or_404(EmployeeDocument, pk=request.POST.get('doc_id'), employee=employee)
            doc.file.delete(save=False)
            doc.delete()
            messages.success(request, 'Documento eliminado.')
            return redirect('personnel:employee_detail', pk=pk)

        elif action == 'add_epp':
            items    = request.POST.get('epp_items', '').strip()
            date_str = request.POST.get('epp_date', '')
            if not items or not date_str:
                messages.error(request, 'Completa los ítems y fecha de la entrega EPP.')
            else:
                epp = EPPDelivery.objects.create(
                    employee=employee, delivery_date=date_str,
                    items=items,
                    signed=bool(request.POST.get('epp_signed')),
                    document=request.FILES.get('epp_doc'),
                    notes=request.POST.get('epp_notes', ''),
                    delivered_by=request.user,
                )
                messages.success(request, f'Entrega EPP registrada para {employee.full_name}.')
            return redirect('personnel:employee_detail', pk=pk)

    return render(request, 'personnel/employee_detail.html', {
        'object':        employee,
        'documents':     documents,
        'epp_deliveries': epp_deliveries,
        'doc_types':     DOC_TYPE_CHOICES,
        'today':         str(timezone.localdate()),
    })


# ── Employee create / update ───────────────────────────────────────────────
class EmployeeCreateView(LoginRequiredMixin, PageTitleMixin, CreateView):
    model = Employee
    template_name = 'personnel/employee_form.html'
    page_title = 'Nuevo empleado'
    fields = ['first_name', 'last_name', 'tax_id', 'birth_date',
              'department', 'position', 'warehouse', 'supervisor',
              'contract_type', 'hire_date', 'base_salary',
              'email', 'phone', 'address',
              'emergency_contact', 'emergency_phone',
              'status', 'active', 'user', 'photo']

    def get_success_url(self):
        return reverse_lazy('personnel:employee_detail', kwargs={'pk': self.object.pk})

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        from warehouses.models import Warehouse
        ctx['warehouses']   = Warehouse.objects.filter(active=True).order_by('code')
        ctx['departments']  = Department.objects.filter(active=True)
        ctx['positions']    = JobPosition.objects.filter(active=True)
        ctx['employees']    = Employee.objects.filter(active=True).order_by('last_name')
        return ctx


class EmployeeUpdateView(LoginRequiredMixin, PageTitleMixin, UpdateView):
    model = Employee
    template_name = 'personnel/employee_form.html'
    page_title = 'Editar empleado'
    fields = ['first_name', 'last_name', 'tax_id', 'birth_date',
              'department', 'position', 'warehouse', 'supervisor',
              'contract_type', 'hire_date', 'termination_date', 'base_salary',
              'email', 'phone', 'address',
              'emergency_contact', 'emergency_phone',
              'status', 'active', 'user', 'photo']

    def get_success_url(self):
        return reverse_lazy('personnel:employee_detail', kwargs={'pk': self.object.pk})

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        from warehouses.models import Warehouse
        ctx['warehouses']   = Warehouse.objects.filter(active=True).order_by('code')
        ctx['departments']  = Department.objects.filter(active=True)
        ctx['positions']    = JobPosition.objects.filter(active=True)
        ctx['employees']    = Employee.objects.filter(active=True).exclude(pk=self.object.pk)
        return ctx


# ── Department CRUD ────────────────────────────────────────────────────────
class DepartmentListView(LoginRequiredMixin, ListView):
    model = Department
    template_name = 'personnel/department_list.html'
    context_object_name = 'departments'


class DepartmentCreateView(LoginRequiredMixin, CreateView):
    model = Department
    template_name = 'personnel/department_form.html'
    fields = ['code', 'name', 'active']
    success_url = reverse_lazy('personnel:department_list')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['title'] = 'Nuevo departamento'
        return ctx


class DepartmentUpdateView(LoginRequiredMixin, UpdateView):
    model = Department
    template_name = 'personnel/department_form.html'
    fields = ['code', 'name', 'active']
    success_url = reverse_lazy('personnel:department_list')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['title'] = f'Editar: {self.object.name}'
        return ctx


# ── JobPosition CRUD ───────────────────────────────────────────────────────
class JobPositionListView(LoginRequiredMixin, ListView):
    model = JobPosition
    template_name = 'personnel/position_list.html'
    context_object_name = 'positions'


class JobPositionCreateView(LoginRequiredMixin, CreateView):
    model = JobPosition
    template_name = 'personnel/position_form.html'
    fields = ['code', 'name', 'active']
    success_url = reverse_lazy('personnel:position_list')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['title'] = 'Nuevo cargo'
        return ctx


class JobPositionUpdateView(LoginRequiredMixin, UpdateView):
    model = JobPosition
    template_name = 'personnel/position_form.html'
    fields = ['code', 'name', 'active']
    success_url = reverse_lazy('personnel:position_list')

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['title'] = f'Editar: {self.object.name}'
        return ctx
