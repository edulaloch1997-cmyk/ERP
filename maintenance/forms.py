from django import forms
from .models import MaintenancePlan, MaintenanceWorkOrder, MaintenanceAttachment
from fixed_assets.models import FixedAsset


class MaintenancePlanForm(forms.ModelForm):
    class Meta:
        model  = MaintenancePlan
        fields = ['asset', 'name', 'description', 'frequency', 'start_date', 'end_date',
                  'annual_budget', 'checklist_required', 'checklist_template', 'active']
        widgets = {
            'asset':          forms.Select(attrs={'class': 'form-select'}),
            'name':           forms.TextInput(attrs={'class': 'form-control'}),
            'frequency':      forms.Select(attrs={'class': 'form-select'}),
            'start_date':     forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'end_date':       forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'description':    forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'checklist_template': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Un ítem por línea…'}),
            'annual_budget':  forms.NumberInput(attrs={'class': 'form-control', 'step': '1000'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['asset'].queryset = FixedAsset.objects.filter(active=True).order_by('code')
        self.fields['asset'].label_from_instance = lambda o: f'{o.code} — {o.name}'
        self.fields['asset'].empty_label = '— Seleccionar activo —'


class MaintenanceWorkOrderForm(forms.ModelForm):
    class Meta:
        model  = MaintenanceWorkOrder
        fields = ['asset', 'plan', 'maintenance_type', 'code', 'scheduled_date', 'executed_date',
                  'status', 'estimated_cost', 'real_cost', 'description', 'checklist_text']
        widgets = {
            'asset':          forms.Select(attrs={'class': 'form-select'}),
            'plan':           forms.Select(attrs={'class': 'form-select'}),
            'code':           forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Ej: OT-2024-001'}),
            'scheduled_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'executed_date':  forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'status':         forms.Select(attrs={'class': 'form-select'}),
            'estimated_cost': forms.NumberInput(attrs={'class': 'form-control', 'step': '1000'}),
            'real_cost':      forms.NumberInput(attrs={'class': 'form-control', 'step': '1000'}),
            'description':    forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'checklist_text': forms.Textarea(attrs={'class': 'form-control', 'rows': 6,
                              'placeholder': 'Checklist paso a paso...'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['asset'].queryset = FixedAsset.objects.filter(active=True).order_by('code')
        self.fields['asset'].label_from_instance = lambda o: f'{o.code} — {o.name}'
        self.fields['asset'].empty_label = '— Seleccionar activo —'
        self.fields['plan'].queryset = MaintenancePlan.objects.select_related('asset').order_by('asset__code', 'name')
        self.fields['plan'].label_from_instance = lambda o: f'{o.asset.code} — {o.name}'
        self.fields['plan'].required = False
        self.fields['plan'].empty_label = '— Sin plan (correctivo) —'
        # Auto-number code
        if not self.instance.pk:
            self.fields['code'].required = False
            self.fields['code'].help_text = 'Dejar en blanco para asignar automáticamente'


class MaintenanceAttachmentForm(forms.ModelForm):
    class Meta:
        model  = MaintenanceAttachment
        fields = ['file', 'name']
        widgets = {
            'file': forms.FileInput(attrs={'class': 'form-control'}),
            'name': forms.TextInput(attrs={'class': 'form-control'}),
        }
