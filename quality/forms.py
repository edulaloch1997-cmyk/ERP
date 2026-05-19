from django import forms
from .models import (LotQualityRecord, QualityControlPoint, QualityAttachment,
                      HACCPProcess, CriticalControlPoint, HACCPRecord)
from inventory.models import Lot


class LotQualityRecordForm(forms.ModelForm):
    lot_search = forms.CharField(
        required=False, label='Buscar lote (producto o N° lote)',
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Código producto o N° lote…'})
    )

    class Meta:
        model = LotQualityRecord
        fields = ['lot_search', 'lot', 'inspection_date', 'status', 'result', 'observations']
        widgets = {
            'inspection_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'result':          forms.TextInput(attrs={'class': 'form-control'}),
            'observations':    forms.Textarea(attrs={'rows': 4, 'class': 'form-control'}),
            'lot':             forms.Select(attrs={'class': 'form-select'}),
            'status':          forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if 'product' in self.fields:
            self.fields['product'].queryset = self.fields['product'].queryset.model.objects.none()
        self.fields['lot'].queryset = Lot.objects.select_related('product').order_by(
            'product__internal_code', 'lot_number'
        )
        self.fields['lot'].label_from_instance = lambda obj: \
            f"{obj.product.internal_code} — {obj.product.name} / Lote: {obj.lot_number} ({obj.get_status_display()})"


class QualityControlPointForm(forms.ModelForm):
    class Meta:
        model = QualityControlPoint
        fields = ['name', 'execution_date', 'result', 'observations']
        widgets = {
            'execution_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'name':           forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: Temperatura, pH, Humedad…'}),
            'result':         forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Resultado medido'}),
            'observations':   forms.Textarea(attrs={'rows': 2, 'class': 'form-control'}),
        }


class QualityAttachmentForm(forms.ModelForm):
    class Meta:
        model  = QualityAttachment
        fields = ['file', 'name']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Nombre del documento'}),
            'file': forms.FileInput(attrs={'class': 'form-control'}),
        }



class HACCPProcessForm(forms.ModelForm):
    class Meta:
        model = HACCPProcess
        fields = ['code', 'name', 'description', 'active']
        widgets = {
            'code':        forms.TextInput(attrs={'class': 'form-control'}),
            'name':        forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }


class CCPForm(forms.ModelForm):
    class Meta:
        model = CriticalControlPoint
        fields = ['number', 'name', 'hazard_type', 'hazard_description',
                  'critical_limit', 'monitoring_procedure', 'corrective_action',
                  'verification', 'frequency', 'responsible', 'active']
        widgets = {
            'number':               forms.TextInput(attrs={'class': 'form-control'}),
            'name':                 forms.TextInput(attrs={'class': 'form-control'}),
            'hazard_type':          forms.Select(attrs={'class': 'form-select'}),
            'hazard_description':   forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'critical_limit':       forms.TextInput(attrs={'class': 'form-control'}),
            'monitoring_procedure': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'corrective_action':    forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'verification':         forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'frequency':            forms.TextInput(attrs={'class': 'form-control'}),
            'responsible':          forms.TextInput(attrs={'class': 'form-control'}),
        }


class HACCPRecordForm(forms.ModelForm):
    class Meta:
        model = HACCPRecord
        fields = ['ccp', 'record_date', 'measured_value', 'status', 'operator',
                  'corrective_action_taken', 'lot', 'attachment', 'notes']
        widgets = {
            'ccp':                    forms.Select(attrs={'class': 'form-select'}),
            'record_date':            forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'}),
            'measured_value':         forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: 72.3°C, pH 4.2, 0.05 ppm…'}),
            'status':                 forms.Select(attrs={'class': 'form-select'}),
            'operator':               forms.TextInput(attrs={'class': 'form-control'}),
            'corrective_action_taken':forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'lot':                    forms.Select(attrs={'class': 'form-select'}),
            'attachment':             forms.FileInput(attrs={'class': 'form-control'}),
            'notes':                  forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['ccp'].queryset = CriticalControlPoint.objects.filter(
            active=True).select_related('process').order_by('process__code', 'number')
        self.fields['ccp'].label_from_instance = \
            lambda o: f'{o.process.code} / PCC {o.number} — {o.name}'
