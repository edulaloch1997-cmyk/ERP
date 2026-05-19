from django import forms
from django.db.models import Q
from django.utils import timezone
from .models import MovementType, InventoryMovement, Lot, InventoryDocument, InventoryDocumentLine
from catalog.models import Product, Supplier


class MovementTypeForm(forms.ModelForm):
    class Meta:
        model = MovementType
        fields = '__all__'


class LotForm(forms.ModelForm):
    class Meta:
        model = Lot
        fields = '__all__'


class MovementForm(forms.ModelForm):
    product_search = forms.CharField(required=False, label='Buscar producto (código interno, barra o nombre)')
    supplier_search = forms.CharField(required=False, label='Buscar proveedor (código, RUT o nombre)')

    class Meta:
        model = InventoryMovement
        fields = [
            'movement_type', 'posting_date', 'document_date', 'product_search', 'product', 'lot', 'supplier_search', 'supplier',
            'warehouse_from', 'storage_from', 'location_from',
            'warehouse_to', 'storage_to', 'location_to',
            'quantity', 'unit_cost', 'reference', 'invoice_number', 'invoice_file', 'delivery_note_number', 'delivery_note_file', 'notes'
        ]
        widgets = {
            'posting_date': forms.DateInput(attrs={'type': 'date'}),
            'document_date': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if 'supplier' in self.fields:
                    from catalog.models import Supplier as _Sup
        self.fields['supplier'].queryset = _Sup.objects.filter(active=True).order_by('name')
        self.fields['supplier'].empty_label = '— Seleccionar proveedor —'
        if 'lot' in self.fields:
            self.fields['lot'].queryset = self.fields['lot'].queryset.model.objects.none()
        if 'product' in self.fields:
            self.fields['product'].queryset = self.fields['product'].queryset.model.objects.none()
        today = timezone.localdate()
        self.fields['posting_date'].initial = today
        self.fields['document_date'].initial = today
        self.fields['product'].required = False
        self.fields['lot'].help_text = 'Selecciona el lote correcto para el movimiento.'
        self.fields['movement_type'].queryset = MovementType.objects.filter(active=True).order_by('code')
        self.fields['movement_type'].label_from_instance = lambda obj: f"{obj.code} - {obj.name}"
        self.fields['supplier'].help_text = 'Para 103 se puede buscar por código, RUT o nombre en la maestra de proveedores.'
        if self.user and not self.user.is_superuser:
            self.fields['movement_type'].queryset = self.user.allowed_movement_types.filter(active=True).order_by('code')
            self.fields['warehouse_from'].queryset = self.user.allowed_warehouses.all().order_by('code')
            self.fields['warehouse_to'].queryset = self.user.allowed_warehouses.all().order_by('code')
        for fname in ['movement_type','product','lot','supplier','warehouse_from','storage_from','location_from','warehouse_to','storage_to','location_to']:
            self.fields[fname].widget.attrs.setdefault('class', 'form-select')
        for fname in ['posting_date','document_date','product_search','supplier_search','quantity','unit_cost','reference','invoice_number','delivery_note_number']:
            self.fields[fname].widget.attrs.setdefault('class', 'form-control')
        self.fields['notes'].widget.attrs.setdefault('class', 'form-control')
        self.fields['notes'].widget.attrs.setdefault('rows', 3)

    def clean(self):
        cleaned = super().clean()
        product_search = cleaned.get('product_search')
        product = cleaned.get('product')
        movement_type = cleaned.get('movement_type')
        supplier_search = cleaned.get('supplier_search')
        supplier = cleaned.get('supplier')
        unit_cost = cleaned.get('unit_cost')
        posting_date = cleaned.get('posting_date')
        invoice_number = cleaned.get('invoice_number')
        delivery_note_number = cleaned.get('delivery_note_number')

        if not product and product_search:
            qs = Product.objects.filter(
                Q(internal_code__iexact=product_search)
                | Q(barcode__iexact=product_search)
                | Q(name__icontains=product_search)
            )
            if qs.count() == 1:
                cleaned['product'] = qs.first()
                self.cleaned_data['product'] = qs.first()
            elif qs.count() > 1:
                raise forms.ValidationError('La búsqueda del producto devolvió múltiples resultados. Selecciona uno.')
        if not cleaned.get('product'):
            raise forms.ValidationError('Debes indicar un producto o usar la búsqueda.')

        if not supplier and supplier_search:
            sqs = Supplier.objects.filter(
                Q(code__iexact=supplier_search)
                | Q(tax_id__iexact=supplier_search)
                | Q(name__icontains=supplier_search)
                | Q(short_name__icontains=supplier_search)
            )
            if sqs.count() == 1:
                cleaned['supplier'] = sqs.first()
                self.cleaned_data['supplier'] = sqs.first()
                supplier = sqs.first()
            elif sqs.count() > 1:
                raise forms.ValidationError('La búsqueda del proveedor devolvió múltiples resultados. Selecciona uno.')

        if self.user and not self.user.is_superuser:
            if posting_date and posting_date > timezone.localdate():
                self.add_error('posting_date', 'No puedes contabilizar una fecha futura.')

        if movement_type:
            if movement_type.requires_supplier and not supplier:
                self.add_error('supplier', f'Para el movimiento {movement_type.code} el proveedor es obligatorio.')
            if movement_type.requires_unit_cost and (unit_cost is None or unit_cost <= 0):
                self.add_error('unit_cost', f'Para el movimiento {movement_type.code} el costo unitario debe ser mayor a cero.')
            if movement_type.requires_invoice_number and not invoice_number:
                self.add_error('invoice_number', f'Para el movimiento {movement_type.code} el número de factura es obligatorio.')
            if movement_type.requires_delivery_note_number and not delivery_note_number:
                self.add_error('delivery_note_number', f'Para el movimiento {movement_type.code} el número de guía de despacho es obligatorio.')

            if movement_type.nature in ('OUT', 'INT') and not cleaned.get('location_from'):
                self.add_error('location_from', 'Debes indicar la ubicación origen.')
            if movement_type.nature in ('IN', 'INT') and movement_type.affects_stock and not cleaned.get('location_to'):
                self.add_error('location_to', 'Debes indicar la ubicación destino.')
        return cleaned


class InventoryDocumentForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if 'warehouse' in self.fields:
                    from warehouses.models import Warehouse as WH
        self.fields['warehouse'].queryset = WH.objects.filter(active=True).order_by('code')
        self.fields['warehouse'].label_from_instance = lambda o: f'{o.code} — {o.name}'
        self.fields['warehouse'].empty_label = '— Seleccionar bodega —'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if 'warehouse' in self.fields:
                    from warehouses.models import Warehouse as WH
        self.fields['warehouse'].queryset = WH.objects.filter(active=True).order_by('code')
        self.fields['warehouse'].label_from_instance = lambda o: f'{o.code} — {o.name}'
        self.fields['warehouse'].empty_label = '— Seleccionar bodega —'

    class Meta:
        model = InventoryDocument
        fields = ['number', 'warehouse', 'posting_date', 'notes']
        widgets = {'posting_date': forms.DateInput(attrs={'type': 'date'})}


class InventoryDocumentLineForm(forms.ModelForm):
    class Meta:
        model = InventoryDocumentLine
        fields = ['counted_quantity', 'recount_quantity']
