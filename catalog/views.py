from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DetailView
from core.mixins import PageTitleMixin
from inventory.models import StockBalance, InventoryMovement
from .models import Unit, Category, Supplier, Product, AssetType
from .forms import (UnitForm, CategoryForm, SupplierForm, AssetTypeForm,
                    ProductBasicForm, ProductPurchaseForm, ProductMRPForm,
                    ProductAccountingForm, ProductQualityForm)


class UnitListView(LoginRequiredMixin, ListView):
    model = Unit; template_name = 'catalog/unit_list.html'

class UnitCreateView(LoginRequiredMixin, PageTitleMixin, CreateView):
    model = Unit; form_class = UnitForm
    template_name = 'common/form.html'; success_url = reverse_lazy('catalog:unit_list')

class UnitUpdateView(LoginRequiredMixin, PageTitleMixin, UpdateView):
    model = Unit; form_class = UnitForm
    template_name = 'common/form.html'; success_url = reverse_lazy('catalog:unit_list')

class CategoryListView(LoginRequiredMixin, ListView):
    model = Category; template_name = 'catalog/category_list.html'

class CategoryCreateView(LoginRequiredMixin, PageTitleMixin, CreateView):
    model = Category; form_class = CategoryForm
    template_name = 'common/form.html'; success_url = reverse_lazy('catalog:category_list')

class CategoryUpdateView(LoginRequiredMixin, PageTitleMixin, UpdateView):
    model = Category; form_class = CategoryForm
    template_name = 'common/form.html'; success_url = reverse_lazy('catalog:category_list')

class AssetTypeListView(LoginRequiredMixin, ListView):
    model = AssetType; template_name = 'catalog/assettype_list.html'

class AssetTypeCreateView(LoginRequiredMixin, PageTitleMixin, CreateView):
    model = AssetType; form_class = AssetTypeForm
    template_name = 'common/form.html'; success_url = reverse_lazy('catalog:assettype_list')

class AssetTypeUpdateView(LoginRequiredMixin, PageTitleMixin, UpdateView):
    model = AssetType; form_class = AssetTypeForm
    template_name = 'common/form.html'; success_url = reverse_lazy('catalog:assettype_list')

class SupplierListView(LoginRequiredMixin, ListView):
    model = Supplier; template_name = 'catalog/supplier_list.html'
    paginate_by = 50

    def get_queryset(self):
        qs = super().get_queryset()
        q = self.request.GET.get('q', '')
        if q:
            qs = qs.filter(Q(code__icontains=q)|Q(name__icontains=q)|Q(tax_id__icontains=q))
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['q'] = self.request.GET.get('q', '')
        return ctx

class SupplierCreateView(LoginRequiredMixin, PageTitleMixin, CreateView):
    model = Supplier; form_class = SupplierForm
    template_name = 'catalog/supplier_form.html'
    success_url = reverse_lazy('catalog:supplier_list')

class SupplierUpdateView(LoginRequiredMixin, PageTitleMixin, UpdateView):
    model = Supplier; form_class = SupplierForm
    template_name = 'catalog/supplier_form.html'
    success_url = reverse_lazy('catalog:supplier_list')

class SupplierDetailView(LoginRequiredMixin, DetailView):
    model = Supplier; template_name = 'catalog/supplier_detail.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['products'] = self.object.products.filter(active=True).order_by('internal_code')
        return ctx


class ProductListView(LoginRequiredMixin, ListView):
    model = Product; template_name = 'catalog/product_list.html'
    paginate_by = 50

    def get_queryset(self):
        qs = super().get_queryset().select_related('unit', 'category')
        q     = self.request.GET.get('q', '')
        ptype = self.request.GET.get('type', '')
        if q:
            qs = qs.filter(Q(internal_code__icontains=q)|Q(name__icontains=q)|Q(barcode__icontains=q))
        if ptype:
            qs = qs.filter(product_type=ptype)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['type_choices'] = Product.TYPE_CHOICES
        ctx['q']    = self.request.GET.get('q', '')
        ctx['type'] = self.request.GET.get('type', '')
        return ctx


TABS = [
    ('basic',      'Datos básicos',  ProductBasicForm),
    ('purchase',   'Compras',        ProductPurchaseForm),
    ('mrp',        'MRP / Lotes',    ProductMRPForm),
    ('accounting', 'Contabilidad',   ProductAccountingForm),
    ('quality',    'Calidad',        ProductQualityForm),
]
TAB_KEYS = [t[0] for t in TABS]


def product_create(request):
    """
    MM01 — crear material.
    ALL forms rendered simultaneously, each with its own prefix.
    Only the active tab is visible via CSS.
    'save_all' validates all, saves once.
    """
    tab_key = request.GET.get('tab', 'basic')
    if tab_key not in TAB_KEYS:
        tab_key = 'basic'

    if request.method == 'POST':
        action = request.POST.get('_action', '')

        # Build all forms from POST
        all_forms = {key: Cls(request.POST, request.FILES, prefix=key)
                     for key, _, Cls in TABS}

        if action == 'save_all':
            # Validate ALL forms
            valid_map = {key: f.is_valid() for key, f in all_forms.items()}
            all_valid = all(valid_map.values())

            if all_valid:
                # Merge cleaned data — later tabs override earlier for shared fields
                product_data = {}
                suppliers = []
                for key, _, _ in TABS:
                    for field, value in all_forms[key].cleaned_data.items():
                        if field == 'suppliers':
                            suppliers = list(value)
                        else:
                            product_data[field] = value
                try:
                    product = Product(**product_data)
                    product.save()
                    if suppliers:
                        product.suppliers.set(suppliers)
                    messages.success(request, f'✓ Material {product.internal_code} creado.')
                    return redirect('catalog:product_detail', pk=product.pk)
                except Exception as e:
                    messages.error(request, f'Error al guardar: {e}')
            else:
                # Jump to first tab with errors
                for key, _, _ in TABS:
                    if not valid_map[key]:
                        tab_key = key
                        break
                messages.error(request,
                    'Hay campos obligatorios sin completar. Revisa las pestañas marcadas.')

        else:
            # User clicked "Siguiente" — just switch tab (forms stay filled via POST values)
            tab_idx = TAB_KEYS.index(tab_key)
            if tab_idx < len(TABS) - 1:
                tab_key = TAB_KEYS[tab_idx + 1]

        return render(request, 'catalog/product_mm01.html', {
            'all_forms': all_forms,
            'tabs':      TABS,
            'tab_key':   tab_key,
            'is_create': True,
        })

    # GET — empty forms
    all_forms = {key: Cls(prefix=key) for key, _, Cls in TABS}
    return render(request, 'catalog/product_mm01.html', {
        'all_forms': all_forms,
        'tabs':      TABS,
        'tab_key':   tab_key,
        'is_create': True,
    })


def product_edit(request, pk):
    """MM02 — edit one tab at a time."""
    product   = get_object_or_404(Product, pk=pk)
    tab_key   = request.GET.get('tab', 'basic')
    if tab_key not in TAB_KEYS:
        tab_key = 'basic'
    tab_idx   = TAB_KEYS.index(tab_key)
    FormClass = TABS[tab_idx][2]

    if request.method == 'POST':
        form = FormClass(request.POST, request.FILES, instance=product, prefix=tab_key)
        if form.is_valid():
            form.save()
            messages.success(request, f'Vista "{TABS[tab_idx][1]}" guardada.')
            return redirect(f"{request.path}?tab={tab_key}")
    else:
        form = FormClass(instance=product, prefix=tab_key)

    # For edit, render single form (not all_forms)
    return render(request, 'catalog/product_mm01.html', {
        'form':      form,
        'tabs':      TABS,
        'tab_key':   tab_key,
        'tab_label': TABS[tab_idx][1],
        'tab_idx':   tab_idx,
        'product':   product,
        'is_create': False,
    })


def product_detail(request, pk):
    """MM03 — display material."""
    product = get_object_or_404(Product, pk=pk)
    stock = StockBalance.objects.filter(
        product=product, quantity__gt=0
    ).select_related('warehouse', 'storage', 'location', 'lot').order_by('lot__expiry_date')
    total_stock    = stock.aggregate(t=Sum('quantity'))['t'] or 0
    last_movements = InventoryMovement.objects.filter(product=product)\
        .select_related('movement_type', 'lot').order_by('-created_at')[:10]
    return render(request, 'catalog/product_detail.html', {
        'object':         product,
        'stock':          stock,
        'total_stock':    total_stock,
        'last_movements': last_movements,
        'tabs':           TABS,
    })


# ── Unit Conversions ────────────────────────────────────────────────────────
from django.views.generic import DeleteView
from .models import UnitConversion, MaterialSubstitute
from .forms import UnitConversionForm, MaterialSubstituteForm


class UnitConversionListView(LoginRequiredMixin, ListView):
    model = UnitConversion
    template_name = 'catalog/conversion_list.html'
    queryset = UnitConversion.objects.select_related('from_unit', 'to_unit').order_by('from_unit__code')


class UnitConversionCreateView(LoginRequiredMixin, PageTitleMixin, CreateView):
    model = UnitConversion
    form_class = UnitConversionForm
    template_name = 'common/form.html'
    success_url = reverse_lazy('catalog:conversion_list')


class UnitConversionUpdateView(LoginRequiredMixin, PageTitleMixin, UpdateView):
    model = UnitConversion
    form_class = UnitConversionForm
    template_name = 'common/form.html'
    success_url = reverse_lazy('catalog:conversion_list')


class UnitConversionDeleteView(LoginRequiredMixin, DeleteView):
    model = UnitConversion
    template_name = 'common/confirm_delete.html'
    success_url = reverse_lazy('catalog:conversion_list')


class MaterialSubstituteCreateView(LoginRequiredMixin, CreateView):
    model = MaterialSubstitute
    form_class = MaterialSubstituteForm
    template_name = 'common/form.html'

    def form_valid(self, form):
        sub = form.save(commit=False)
        sub.product_id = self.kwargs['pk']
        sub.save()
        messages.success(self.request, 'Sustituto agregado.')
        return redirect('catalog:product_detail', pk=self.kwargs['pk'])


class MaterialSubstituteDeleteView(LoginRequiredMixin, DeleteView):
    model = MaterialSubstitute
    template_name = 'common/confirm_delete.html'

    def get_success_url(self):
        return reverse_lazy('catalog:product_detail', kwargs={'pk': self.object.product_id})


# ── Product search AJAX (used by material picker widget everywhere) ────────
from django.http import JsonResponse as _JsonResponse

def product_search_api(request):
    """
    GET /catalog/search/?q=arroz&types=MP,IN,PT&limit=20
    Returns JSON list of matching products for the live-search widget.
    """
    q     = request.GET.get('q', '').strip()
    types = [t.strip() for t in request.GET.get('types', '').split(',') if t.strip()]
    limit = min(int(request.GET.get('limit', 20)), 50)

    qs = Product.objects.filter(active=True).select_related('unit')
    if q:
        from django.db.models import Q
        qs = qs.filter(
            Q(internal_code__icontains=q) |
            Q(name__icontains=q) |
            Q(barcode__icontains=q)
        )
    if types:
        qs = qs.filter(product_type__in=types)

    qs = qs.order_by('internal_code')[:limit]
    data = [{
        'id':   p.pk,
        'code': p.internal_code,
        'name': p.name,
        'type': p.product_type,
        'unit': p.unit.code,
    } for p in qs]
    return _JsonResponse({'results': data})
