from django import forms
from .models import PurchaseOrder, PurchaseOrderLine, POReceipt


class PurchaseOrderForm(forms.ModelForm):
    class Meta:
        model  = PurchaseOrder
        fields = ['supplier', 'warehouse', 'order_date', 'expected_date', 'notes']
        widgets = {
            'supplier':      forms.Select(attrs={'class': 'form-select'}),
            'warehouse':     forms.Select(attrs={'class': 'form-select'}),
            'order_date':    forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'expected_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'notes':         forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from warehouses.models import Warehouse as WH
        from catalog.models import Supplier
        self.fields['warehouse'].queryset = WH.objects.filter(active=True).order_by('code')
        self.fields['warehouse'].label_from_instance = lambda o: f'{o.code} — {o.name}'
        self.fields['warehouse'].empty_label = '— Seleccionar bodega —'
        self.fields['supplier'].queryset = Supplier.objects.filter(active=True).order_by('name')
        self.fields['supplier'].empty_label = '— Seleccionar proveedor —'
        if 'supplier' in self.fields:
                    from catalog.models import Supplier as _Sup
        self.fields['supplier'].queryset = _Sup.objects.filter(active=True).order_by('name')
        self.fields['supplier'].empty_label = '— Seleccionar proveedor —'
        for f in ['supplier', 'warehouse']:
            self.fields[f].widget.attrs['class'] = 'form-select'


class PurchaseOrderLineForm(forms.ModelForm):
    class Meta:
        model  = PurchaseOrderLine
        fields = ['quantity_ordered', 'unit_price', 'notes']
        widgets = {
            'product':          forms.Select(attrs={'class': 'form-select'}),
            'quantity_ordered':  forms.NumberInput(attrs={'class': 'form-control', 'step': '0.001'}),
            'unit_price':       forms.NumberInput(attrs={'class': 'form-control', 'step': '0.0001'}),
            'notes':            forms.TextInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if 'product' in self.fields:
            self.fields['product'].queryset = self.fields['product'].queryset.model.objects.none()
        from catalog.models import Product


class POReceiptForm(forms.ModelForm):
    class Meta:
        model  = POReceipt
        fields = ['receipt_date', 'invoice_number', 'delivery_note', 'notes']
        widgets = {
            'receipt_date':   forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'invoice_number': forms.TextInput(attrs={'class': 'form-control'}),
            'delivery_note':  forms.TextInput(attrs={'class': 'form-control'}),
            'notes':          forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }
