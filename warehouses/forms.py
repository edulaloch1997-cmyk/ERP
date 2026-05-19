from django import forms
from .models import Warehouse, Storage, Location


class WarehouseForm(forms.ModelForm):
    auto_create_defaults = forms.BooleanField(
        required=False, initial=True,
        label='Crear almacenes y ubicaciones base automáticamente',
        help_text='Crea los almacenes Recepción, Disponible, Cuarentena, Producción y Despacho '
                  'con su ubicación genérica (IM) o grilla de ubicaciones (WMS).'
    )

    class Meta:
        model  = Warehouse
        fields = ['code', 'name', 'management_type', 'active']
        widgets = {
            'code':            forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: B001'}),
            'name':            forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Bodega Principal'}),
            'management_type': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # On edit, hide auto_create_defaults
        if self.instance and self.instance.pk:
            self.fields.pop('auto_create_defaults', None)


class StorageForm(forms.ModelForm):
    auto_create_generic_location = forms.BooleanField(
        required=False, initial=True,
        label='Crear ubicación genérica automáticamente',
        help_text='Solo para bodegas IM. Crea una ubicación "GEN-001" como ubicación por defecto.'
    )

    class Meta:
        model  = Storage
        fields = ['warehouse', 'code', 'name',
                  'is_reception', 'is_production', 'is_dispatch', 'is_quarantine',
                  'active']
        widgets = {
            'warehouse':     forms.Select(attrs={'class': 'form-select'}),
            'code':          forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: 0001'}),
            'name':          forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Disponible'}),
        }

    def __init__(self, *args, warehouse=None, **kwargs):
        super().__init__(*args, **kwargs)
        if warehouse:
            self.fields['warehouse'].initial   = warehouse
            self.fields['warehouse'].queryset  = Warehouse.objects.filter(pk=warehouse.pk)
        if self.instance and self.instance.pk:
            self.fields.pop('auto_create_generic_location', None)


class LocationForm(forms.ModelForm):
    class Meta:
        model  = Location
        fields = ['storage', 'code', 'aisle', 'level', 'position', 'is_generic', 'active']
        widgets = {
            'storage':  forms.Select(attrs={'class': 'form-select'}),
            'code':     forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: A-01-01'}),
            'aisle':    forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: A'}),
            'level':    forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: 01'}),
            'position': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: 01'}),
        }

    def __init__(self, *args, storage=None, **kwargs):
        super().__init__(*args, **kwargs)
        if storage:
            self.fields['storage'].initial  = storage
            self.fields['storage'].queryset = Storage.objects.filter(pk=storage.pk)


class BulkLocationForm(forms.Form):
    """Create a grid of WMS locations in one shot."""
    storage   = forms.ModelChoiceField(
        queryset=Storage.objects.all(),
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Almacén',
    )
    aisles    = forms.CharField(
        max_length=200, label='Pasillos (separados por coma)',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'A,B,C'}),
        help_text='Ej: A,B,C  →  genera pasillos A, B y C'
    )
    levels    = forms.CharField(
        max_length=200, label='Niveles (separados por coma)',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '01,02,03'}),
    )
    positions = forms.CharField(
        max_length=200, label='Posiciones por nivel (separadas por coma)',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '01,02,03,04,05'}),
    )

    def get_combinations(self):
        aisles    = [a.strip() for a in self.cleaned_data['aisles'].split(',') if a.strip()]
        levels    = [l.strip() for l in self.cleaned_data['levels'].split(',') if l.strip()]
        positions = [p.strip() for p in self.cleaned_data['positions'].split(',') if p.strip()]
        return [
            (f'{a}-{lv}-{pos}', a, lv, pos)
            for a in aisles
            for lv in levels
            for pos in positions
        ]
