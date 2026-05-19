from django import forms
from django.utils import timezone
from .models import BOM, BOMLine, ProductionOrder, ProductionConfirmation, ProductionConfirmationLine
from catalog.models import Product, Unit
from warehouses.models import Warehouse, Storage, Location


class BOMForm(forms.ModelForm):
    class Meta:
        model = BOM
        fields = ['code', 'warehouse', 'base_qty', 'base_unit', 'version',
                  'valid_from', 'valid_to', 'yield_pct', 'notes', 'active']
        widgets = {
            'code':       forms.TextInput(attrs={'class': 'form-control',
                          'placeholder': 'Dejar en blanco → BOM-00001'}),
            'base_qty':   forms.NumberInput(attrs={'class': 'form-control', 'step': '0.001'}),
            'base_unit':  forms.Select(attrs={'class': 'form-select'}),
            'version':    forms.TextInput(attrs={'class': 'form-control'}),
            'valid_from': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'valid_to':   forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'yield_pct':  forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'notes':      forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'warehouse':  forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['code'].required = False
        self.fields['code'].help_text = 'Dejar en blanco → BOM-00001'
        self.fields['warehouse'].queryset = Warehouse.objects.filter(active=True).order_by('code')
        self.fields['warehouse'].label_from_instance = lambda o: f'{o.code} — {o.name}'
        self.fields['warehouse'].empty_label = '— Seleccionar bodega de producción —'


class BOMLineForm(forms.ModelForm):
    class Meta:
        model = BOMLine
        fields = ['item_number', 'quantity', 'unit', 'scrap_pct', 'notes']
        widgets = {
            'item_number': forms.NumberInput(attrs={'class': 'form-control form-control-sm', 'step': '10'}),
            'quantity':    forms.NumberInput(attrs={'class': 'form-control form-control-sm', 'step': '0.000001'}),
            'unit':        forms.Select(attrs={'class': 'form-select form-select-sm'}),
            'scrap_pct':   forms.NumberInput(attrs={'class': 'form-control form-control-sm', 'step': '0.01'}),
            'notes':       forms.TextInput(attrs={'class': 'form-control form-control-sm'}),
        }
    # component and storage assigned manually in view from material picker POST


class ProductionOrderForm(forms.ModelForm):
    class Meta:
        model = ProductionOrder
        fields = ['bom', 'product', 'target_qty', 'unit', 'warehouse',
                  'storage_pt', 'location_pt', 'planned_start', 'planned_end', 'notes']
        widgets = {
            'bom':          forms.Select(attrs={'class': 'form-select'}),
            'product':      forms.Select(attrs={'class': 'form-select'}),
            'target_qty':   forms.NumberInput(attrs={'class': 'form-control', 'step': '0.001'}),
            'unit':         forms.Select(attrs={'class': 'form-select'}),
            'warehouse':    forms.Select(attrs={'class': 'form-select'}),
            'storage_pt':   forms.Select(attrs={'class': 'form-select'}),
            'location_pt':  forms.Select(attrs={'class': 'form-select'}),
            'planned_start':forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'planned_end':  forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'notes':        forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from warehouses.models import Warehouse as WH
        self.fields['warehouse'].queryset = WH.objects.filter(active=True).order_by('code')
        self.fields['warehouse'].label_from_instance = lambda o: f'{o.code} — {o.name}'
        self.fields['warehouse'].empty_label = '— Seleccionar bodega de producción —'
        from catalog.models import Product
        self.fields['product'].queryset = Product.objects.none()
        self.fields['bom'].queryset = BOM.objects.filter(active=True).select_related('product')
        self.fields['bom'].label_from_instance = lambda o: f'{o.code} — {o.product.internal_code} v{o.version}'
        self.fields['product'].queryset = Product.objects.filter(
            product_type__in=['PT', 'FERT', 'HALB', 'SF'], active=True
        ).order_by('internal_code')
        self.fields['product'].label_from_instance = lambda o: f'{o.internal_code} — {o.name}'


class GoodsReceiptForm(forms.Form):
    """CORT — Notificación de entrada de PT."""
    lot_number  = forms.CharField(label='N° Lote PT', max_length=50,
                                   widget=forms.TextInput(attrs={'class': 'form-control'}))
    expiry_date = forms.DateField(label='Fecha vencimiento', required=False,
                                   widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}))
    quantity    = forms.DecimalField(label='Cantidad notificada', max_digits=14, decimal_places=3,
                                      widget=forms.NumberInput(attrs={'class': 'form-control', 'step': '0.001'}))
    storage     = forms.ModelChoiceField(label='Almacén destino PT',
                                          queryset=Storage.objects.none(),
                                          widget=forms.Select(attrs={'class': 'form-select'}))
    location    = forms.ModelChoiceField(label='Ubicación destino PT',
                                          queryset=Location.objects.none(),
                                          widget=forms.Select(attrs={'class': 'form-select'}))

    def __init__(self, *args, warehouse=None, **kwargs):
        super().__init__(*args, **kwargs)
        if warehouse:
            self.fields['storage'].queryset = Storage.objects.filter(
                warehouse=warehouse, active=True)
            self.fields['location'].queryset = Location.objects.filter(
                storage__warehouse=warehouse, active=True)
