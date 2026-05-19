from django import forms
from .models import Transfer, TransferLine


class TransferForm(forms.ModelForm):
    class Meta:
        model  = Transfer
        fields = ['warehouse_from', 'warehouse_to', 'requested_date', 'notes']
        widgets = {
            'warehouse_from':  forms.Select(attrs={'class': 'form-select'}),
            'warehouse_to':    forms.Select(attrs={'class': 'form-select'}),
            'requested_date':  forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'notes':           forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }

    def clean(self):
        cd = super().clean()
        wf = cd.get('warehouse_from')
        wt = cd.get('warehouse_to')
        if wf and wt and wf == wt:
            raise forms.ValidationError('La bodega origen y destino deben ser distintas.')
        return cd


class TransferLineForm(forms.ModelForm):
    stock_search = forms.CharField(
        required=False,
        label='Buscar producto',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Código o nombre…'}),
    )

    class Meta:
        model  = TransferLine
        fields = ['stock_search', 'lot', 'storage_from', 'location_from',
                  'storage_to', 'location_to', 'quantity_requested', 'unit_cost']
        widgets = {
            'product':          forms.Select(attrs={'class': 'form-select'}),
            'lot':              forms.Select(attrs={'class': 'form-select'}),
            'storage_from':     forms.Select(attrs={'class': 'form-select'}),
            'location_from':    forms.Select(attrs={'class': 'form-select'}),
            'storage_to':       forms.Select(attrs={'class': 'form-select'}),
            'location_to':      forms.Select(attrs={'class': 'form-select'}),
            'quantity_requested': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.001', 'min': '0.001'}),
            'unit_cost':        forms.NumberInput(attrs={'class': 'form-control', 'step': '0.0001'}),
        }

    def __init__(self, *args, warehouse_from=None, warehouse_to=None, **kwargs):
        super().__init__(*args, **kwargs)
        if 'lot' in self.fields:
            self.fields['lot'].queryset = self.fields['lot'].queryset.model.objects.none()
        if 'product' in self.fields:
            self.fields['product'].queryset = self.fields['product'].queryset.model.objects.none()
        from warehouses.models import Location
        self.fields['lot'].required = False
        if warehouse_from:
            self.fields['storage_from'].queryset  = warehouse_from.storages.filter(active=True)
            self.fields['location_from'].queryset = Location.objects.filter(
                storage__warehouse=warehouse_from, active=True)
        if warehouse_to:
            self.fields['storage_to'].queryset  = warehouse_to.storages.filter(active=True)
            self.fields['location_to'].queryset = Location.objects.filter(
                storage__warehouse=warehouse_to, active=True)
