from django import forms
from .models import Unit, Category, Supplier, Product, AssetType, UnitConversion, MaterialSubstitute


class UnitForm(forms.ModelForm):
    class Meta:
        model = Unit
        fields = '__all__'
        widgets = {
            'code': forms.TextInput(attrs={'class':'form-control'}),
            'name': forms.TextInput(attrs={'class':'form-control'}),
        }


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = '__all__'
        widgets = {
            'code': forms.TextInput(attrs={'class':'form-control'}),
            'name': forms.TextInput(attrs={'class':'form-control'}),
        }


class AssetTypeForm(forms.ModelForm):
    class Meta:
        model = AssetType
        fields = '__all__'
        widgets = {
            'code':        forms.TextInput(attrs={'class':'form-control'}),
            'name':        forms.TextInput(attrs={'class':'form-control'}),
            'description': forms.Textarea(attrs={'class':'form-control','rows':2}),
        }


class SupplierForm(forms.ModelForm):
    class Meta:
        model = Supplier
        fields = '__all__'
        widgets = {
            'code':          forms.TextInput(attrs={'class':'form-control'}),
            'tax_id':        forms.TextInput(attrs={'class':'form-control'}),
            'name':          forms.TextInput(attrs={'class':'form-control'}),
            'short_name':    forms.TextInput(attrs={'class':'form-control'}),
            'supplier_type': forms.Select(attrs={'class':'form-select'}),
            'currency':      forms.Select(attrs={'class':'form-select'}),
            'country':       forms.TextInput(attrs={'class':'form-control'}),
            'payment_terms': forms.TextInput(attrs={'class':'form-control'}),
            'incoterm':      forms.TextInput(attrs={'class':'form-control'}),
            'email':         forms.EmailInput(attrs={'class':'form-control'}),
            'phone':         forms.TextInput(attrs={'class':'form-control'}),
            'address':       forms.TextInput(attrs={'class':'form-control'}),
            'contact_name':  forms.TextInput(attrs={'class':'form-control'}),
            'lead_time_days':forms.NumberInput(attrs={'class':'form-control'}),
            'notes':         forms.Textarea(attrs={'class':'form-control','rows':2}),
        }


# ── SAP MM01-style tabbed product form ────────────────────────────────────

class ProductBasicForm(forms.ModelForm):
    """Vista 1: Datos básicos"""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['internal_code'].required = False
        self.fields['internal_code'].help_text = (
            'Dejar en blanco para código automático (ej: MP-0000001). '
            'O ingresa un código personalizado.'
        )

    class Meta:
        model = Product
        fields = ['internal_code','barcode','name','name_short','category','unit',
                  'unit_purchase','product_type','weight_gross','weight_net','active']
        widgets = {
            'internal_code': forms.TextInput(attrs={'class':'form-control',
                                               'placeholder':'Dejar en blanco — se asigna automáticamente'}),
            'barcode':       forms.TextInput(attrs={'class':'form-control'}),
            'name':          forms.TextInput(attrs={'class':'form-control'}),
            'name_short':    forms.TextInput(attrs={'class':'form-control','maxlength':40}),
            'category':      forms.Select(attrs={'class':'form-select'}),
            'unit':          forms.Select(attrs={'class':'form-select'}),
            'unit_purchase': forms.Select(attrs={'class':'form-select'}),
            'product_type':  forms.Select(attrs={'class':'form-select'}),
            'weight_gross':  forms.NumberInput(attrs={'class':'form-control','step':'0.001'}),
            'weight_net':    forms.NumberInput(attrs={'class':'form-control','step':'0.001'}),
        }


class ProductPurchaseForm(forms.ModelForm):
    """Vista 2: Compras"""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.required = False

    def clean(self):
        cd = super().clean()
        # Coerce empty decimal/int fields to their defaults
        decimal_defaults = {
            'min_order_qty': 0, 'price_unit': 0, 'overdelivery_tol': 10,
            'underdelivery_tol': 5,
        }
        int_defaults = {'price_unit_qty': 1, 'lead_time_days': 0, 'gr_processing_time': 0}
        for field, default in decimal_defaults.items():
            if field in cd and (cd[field] is None or cd[field] == ''):
                cd[field] = default
        for field, default in int_defaults.items():
            if field in cd and (cd[field] is None or cd[field] == ''):
                cd[field] = default
        return cd

    class Meta:
        model = Product
        fields = ['purchasing_group','purchase_order_unit','min_order_qty','price_unit',
                  'price_unit_qty','lead_time_days','overdelivery_tol','underdelivery_tol',
                  'gr_processing_time','suppliers']
        widgets = {
            'purchasing_group':   forms.TextInput(attrs={'class':'form-control'}),
            'purchase_order_unit':forms.Select(attrs={'class':'form-select'}),
            'min_order_qty':      forms.NumberInput(attrs={'class':'form-control','step':'0.001'}),
            'price_unit':         forms.NumberInput(attrs={'class':'form-control','step':'0.0001'}),
            'price_unit_qty':     forms.NumberInput(attrs={'class':'form-control'}),
            'lead_time_days':     forms.NumberInput(attrs={'class':'form-control'}),
            'overdelivery_tol':   forms.NumberInput(attrs={'class':'form-control','step':'0.01'}),
            'underdelivery_tol':  forms.NumberInput(attrs={'class':'form-control','step':'0.01'}),
            'gr_processing_time': forms.NumberInput(attrs={'class':'form-control'}),
            'suppliers':          forms.SelectMultiple(attrs={'class':'form-select','size':6}),
        }


class ProductMRPForm(forms.ModelForm):
    """Vista 3: MRP / Planificación"""

    def clean(self):
        cd = super().clean()
        for field, default in {'reorder_point': 0, 'min_stock': 0, 'max_stock': 0, 'lot_size': 0, 'safety_stock': 0}.items():
            if field in cd and (cd[field] is None or cd[field] == ''):
                cd[field] = default
        for field, default in {'shelf_life_days': 0, 'min_remaining_shelf_life': 0}.items():
            if field in cd and (cd[field] is None or cd[field] == ''):
                cd[field] = default
        return cd
    class Meta:
        model = Product
        fields = ['mrp_type','proc_type','reorder_point','min_stock','max_stock',
                  'lot_size','safety_stock','controls_lot','controls_expiry',
                  'shelf_life_days','min_remaining_shelf_life']
        widgets = {
            'mrp_type':     forms.Select(attrs={'class':'form-select'}),
            'proc_type':    forms.Select(attrs={'class':'form-select'}),
            'reorder_point':forms.NumberInput(attrs={'class':'form-control','step':'0.001'}),
            'min_stock':    forms.NumberInput(attrs={'class':'form-control','step':'0.001'}),
            'max_stock':    forms.NumberInput(attrs={'class':'form-control','step':'0.001'}),
            'lot_size':     forms.NumberInput(attrs={'class':'form-control','step':'0.001'}),
            'safety_stock': forms.NumberInput(attrs={'class':'form-control','step':'0.001'}),
            'shelf_life_days':            forms.NumberInput(attrs={'class':'form-control'}),
            'min_remaining_shelf_life':   forms.NumberInput(attrs={'class':'form-control'}),
        }


class ProductAccountingForm(forms.ModelForm):
    """Vista 4: Contabilidad / Valoración"""

    def clean(self):
        cd = super().clean()
        for field, default in {'standard_cost': 0, 'moving_avg_price': 0, 'last_purchase_price': 0, 'sale_price': 0, 'tax_rate': 19}.items():
            if field in cd and (cd[field] is None or cd[field] == ''):
                cd[field] = default
        for field, default in {}.items():
            if field in cd and (cd[field] is None or cd[field] == ''):
                cd[field] = default
        return cd
    class Meta:
        model = Product
        fields = ['price_control','standard_cost','moving_avg_price','last_purchase_price',
                  'valuation_class','sale_price','tax_rate']
        widgets = {
            'price_control':      forms.Select(attrs={'class':'form-select'}),
            'standard_cost':      forms.NumberInput(attrs={'class':'form-control','step':'0.0001'}),
            'moving_avg_price':   forms.NumberInput(attrs={'class':'form-control','step':'0.0001'}),
            'last_purchase_price':forms.NumberInput(attrs={'class':'form-control','step':'0.0001'}),
            'valuation_class':    forms.TextInput(attrs={'class':'form-control'}),
            'sale_price':         forms.NumberInput(attrs={'class':'form-control','step':'0.0001'}),
            'tax_rate':           forms.NumberInput(attrs={'class':'form-control','step':'0.01'}),
        }


class ProductQualityForm(forms.ModelForm):
    """Vista 5: Calidad"""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.required = False

    class Meta:
        model = Product
        fields = ['qm_active','qm_inspection_type','certificate_required']
        widgets = {
            'qm_inspection_type': forms.TextInput(attrs={'class':'form-control'}),
        }


# Unified form for bulk/import use
class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['internal_code','barcode','name','category','unit','product_type',
                  'controls_lot','controls_expiry','shelf_life_days','standard_cost',
                  'sale_price','active','suppliers']
        widgets = {
            'suppliers': forms.SelectMultiple(attrs={'class':'form-select','size':4}),
        }


class UnitConversionForm(forms.ModelForm):
    class Meta:
        model = UnitConversion
        fields = ['from_unit', 'to_unit', 'factor']
        widgets = {
            'from_unit': forms.Select(attrs={'class': 'form-select'}),
            'to_unit':   forms.Select(attrs={'class': 'form-select'}),
            'factor':    forms.NumberInput(attrs={'class': 'form-control', 'step': '0.000001'}),
        }


class MaterialSubstituteForm(forms.ModelForm):
    class Meta:
        model = MaterialSubstitute
        fields = ['substitute', 'factor', 'priority', 'notes', 'active']
        widgets = {
            'substitute': forms.Select(attrs={'class': 'form-select'}),
            'factor':     forms.NumberInput(attrs={'class': 'form-control', 'step': '0.0001'}),
            'priority':   forms.Select(attrs={'class': 'form-select'}),
            'notes':      forms.TextInput(attrs={'class': 'form-control'}),
        }
