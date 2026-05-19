from django import forms
from .models import Customer, SalesOrder, SalesOrderLine


class CustomerForm(forms.ModelForm):
    class Meta:
        model  = Customer
        fields = ['code', 'tax_id', 'name', 'short_name', 'email', 'phone',
                  'address', 'active']
        widgets = {
            'code':      forms.TextInput(attrs={'class': 'form-control',
                         'placeholder': 'Dejar en blanco → CLI-000001-1'}),
            'tax_id':    forms.TextInput(attrs={'class': 'form-control',
                         'placeholder': 'Ej: 12.345.678-9'}),
            'name':      forms.TextInput(attrs={'class': 'form-control'}),
            'short_name':forms.TextInput(attrs={'class': 'form-control'}),
            'email':     forms.EmailInput(attrs={'class': 'form-control'}),
            'phone':     forms.TextInput(attrs={'class': 'form-control'}),
            'address':   forms.TextInput(attrs={'class': 'form-control',
                         'placeholder': 'Dirección principal y de despacho'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['code'].required = False
        self.fields['code'].help_text = 'Dejar en blanco para código automático CLI-000001-1'
        if 'active' in self.fields:
            self.fields['active'].widget = forms.CheckboxInput()


class SalesOrderForm(forms.ModelForm):
    class Meta:
        model = SalesOrder
        fields = ['number', 'customer', 'warehouse', 'order_date', 'requested_date', 'delivery_address', 'notes']
        widgets = {
            'order_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'requested_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'delivery_address': forms.TextInput(attrs={'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from warehouses.models import Warehouse as WH
        self.fields['warehouse'].queryset = WH.objects.filter(active=True).order_by('code')
        self.fields['warehouse'].label_from_instance = lambda o: f'{o.code} — {o.name}'
        self.fields['warehouse'].empty_label = '— Seleccionar bodega —'
        self.fields['customer'].queryset = Customer.objects.filter(active=True).order_by('code')
        self.fields['customer'].label_from_instance = lambda o: f'{o.code} — {o.name}'
        self.fields['customer'].empty_label = '— Seleccionar cliente —'
        self.fields['number'].required = False
        for f in ['number', 'delivery_address', 'notes']:
            if f in self.fields:
                self.fields[f].widget.attrs.setdefault('class', 'form-control')


class SalesOrderLineForm(forms.ModelForm):
    class Meta:
        model = SalesOrderLine
        exclude = ['order', 'quantity_dispatched']
        widgets = {
            'quantity_ordered': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.001'}),
            'unit_price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.0001'}),
            'notes': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if 'product' in self.fields:
            self.fields['product'].queryset = self.fields['product'].queryset.model.objects.none()
        self.fields['product'].widget.attrs['class'] = 'form-select'
