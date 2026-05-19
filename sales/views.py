from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from core.mixins import PageTitleMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView
from .models import Customer, SalesOrder, SalesOrderLine
from .forms import CustomerForm, SalesOrderForm, SalesOrderLineForm


class CustomerListView(LoginRequiredMixin, ListView):
    model = Customer
    template_name = 'sales/customer_list.html'
    paginate_by = 50

    def get_queryset(self):
        qs = super().get_queryset()
        q = self.request.GET.get('q')
        if q:
            qs = qs.filter(name__icontains=q) | qs.filter(code__icontains=q)
        return qs


class CustomerCreateView(LoginRequiredMixin, PageTitleMixin, CreateView):
    model = Customer
    form_class = CustomerForm
    template_name = 'common/form.html'
    success_url = reverse_lazy('sales:customer_list')


class CustomerUpdateView(LoginRequiredMixin, PageTitleMixin, UpdateView):
    model = Customer
    form_class = CustomerForm
    template_name = 'common/form.html'
    success_url = reverse_lazy('sales:customer_list')


class SOListView(LoginRequiredMixin, ListView):
    model = SalesOrder
    template_name = 'sales/so_list.html'
    paginate_by = 50

    def get_queryset(self):
        qs = super().get_queryset().select_related('customer', 'warehouse')
        q = self.request.GET.get('q')
        if q:
            qs = qs.filter(number__icontains=q) | qs.filter(customer__name__icontains=q)
        status = self.request.GET.get('status')
        if status:
            qs = qs.filter(status=status)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['status_choices'] = SalesOrder.STATUS_CHOICES
        ctx['q'] = self.request.GET.get('q', '')
        ctx['status_filter'] = self.request.GET.get('status', '')
        return ctx


class SOCreateView(LoginRequiredMixin, PageTitleMixin, CreateView):
    model = SalesOrder
    form_class = SalesOrderForm
    template_name = 'sales/so_form.html'

    def form_valid(self, form):
        self.object = form.save(commit=False)
        self.object.created_by = self.request.user
        self.object.save()
        messages.success(self.request, f'Pedido {self.object.number} creado.')
        return redirect('sales:so_detail', pk=self.object.pk)


class SOUpdateView(LoginRequiredMixin, PageTitleMixin, UpdateView):
    model = SalesOrder
    form_class = SalesOrderForm
    template_name = 'sales/so_form.html'
    success_url = reverse_lazy('sales:so_list')


def so_detail(request, pk):
    so = get_object_or_404(SalesOrder, pk=pk)
    line_form = SalesOrderLineForm()

    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'add_line' and so.status == 'DRAFT':
            from catalog.models import Product as CatProduct
            from decimal import Decimal, InvalidOperation
            product_id = request.POST.get('product', '').strip()
            qty_str    = request.POST.get('quantity_ordered', '').strip()
            price_str  = request.POST.get('unit_price', '0').strip()
            if not product_id:
                messages.error(request, 'Selecciona un material.')
            elif not qty_str:
                messages.error(request, 'Ingresa la cantidad.')
            else:
                try:
                    from sales.models import SalesOrderLine
                    SalesOrderLine.objects.create(
                        order=so,
                        product=CatProduct.objects.get(pk=product_id),
                        quantity_ordered=Decimal(qty_str),
                        unit_price=Decimal(price_str) if price_str else Decimal('0'),
                        notes=request.POST.get('notes', ''),
                    )
                    messages.success(request, 'Línea agregada.')
                    return redirect('sales:so_detail', pk=pk)
                except Exception as e:
                    messages.error(request, f'Error: {e}')
        elif action == 'delete_line' and so.status == 'DRAFT':
            SalesOrderLine.objects.filter(pk=request.POST.get('line_id'), order=so).delete()
            return redirect('sales:so_detail', pk=pk)
        elif action == 'confirm' and so.status == 'DRAFT':
            so.status = 'CONFIRMED'
            so.save(update_fields=['status'])
            messages.success(request, 'Pedido confirmado.')
            return redirect('sales:so_detail', pk=pk)
        elif action == 'cancel' and so.status in ('DRAFT', 'CONFIRMED'):
            so.status = 'CANCELLED'
            so.save(update_fields=['status'])
            messages.warning(request, 'Pedido anulado.')
            return redirect('sales:so_list')

    return render(request, 'sales/so_detail.html', {'object': so, 'line_form': line_form})
