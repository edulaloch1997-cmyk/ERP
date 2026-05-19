from django import forms
from .models import FixedAsset
from catalog.models import AssetType


class FixedAssetForm(forms.ModelForm):
    class Meta:
        model  = FixedAsset
        fields = '__all__'
        widgets = {
            'purchase_date':   forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'start_use_date':  forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'description':     forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
            'code':            forms.TextInput(attrs={'class': 'form-control'}),
            'name':            forms.TextInput(attrs={'class': 'form-control'}),
            'brand':           forms.TextInput(attrs={'class': 'form-control'}),
            'model':           forms.TextInput(attrs={'class': 'form-control'}),
            'serial_number':   forms.TextInput(attrs={'class': 'form-control'}),
            'plate':           forms.TextInput(attrs={'class': 'form-control'}),
            'purchase_value':  forms.NumberInput(attrs={'class': 'form-control', 'step': '1'}),
            'residual_value':  forms.NumberInput(attrs={'class': 'form-control', 'step': '1'}),
            'current_value':   forms.NumberInput(attrs={'class': 'form-control', 'step': '1'}),
            'useful_life_years': forms.NumberInput(attrs={'class': 'form-control'}),
            'asset_type':      forms.Select(attrs={'class': 'form-select'}),
            'supplier':        forms.Select(attrs={'class': 'form-select'}),
            'warehouse':       forms.Select(attrs={'class': 'form-select'}),
            'status':          forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if 'warehouse' in self.fields:
                    from warehouses.models import Warehouse as WH
        self.fields['warehouse'].queryset = WH.objects.filter(active=True).order_by('code')
        self.fields['warehouse'].label_from_instance = lambda o: f'{o.code} — {o.name}'
        self.fields['warehouse'].empty_label = '— Seleccionar bodega —'
        if 'supplier' in self.fields:
            from catalog.models import Supplier as _Sup
            self.fields['supplier'].queryset = _Sup.objects.filter(active=True).order_by('name')
        self.fields['supplier'].empty_label = '— Seleccionar proveedor —'
        if 'code' in self.fields:
            self.fields['code'].required = False
            self.fields['code'].help_text = 'Dejar en blanco para código automático (ej: EQP-00001)'
        self.fields['asset_type'].queryset = AssetType.objects.all().order_by('name')
        self.fields['asset_type'].empty_label = '— Selecciona tipo de activo —'
        # plate only shown when asset_type requires it (handled via JS)
        self.fields['plate'].required = False
