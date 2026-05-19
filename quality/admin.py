from django.contrib import admin
from .models import (
    LotQualityRecord, QualityControlPoint, QualityAttachment,
    HACCPProcess, CriticalControlPoint, HACCPRecord,
    QualityFormType, QualityFormField, QualityFormRecord, QualityFormAnswer,
)


class QualityFormFieldInline(admin.TabularInline):
    model = QualityFormField
    extra = 3
    fields = ['order', 'label', 'field_type', 'options', 'required', 'min_value', 'max_value']


@admin.register(QualityFormType)
class QualityFormTypeAdmin(admin.ModelAdmin):
    list_display  = ['code', 'name', 'category', 'frequency', 'requires_validation', 'requires_employee', 'active']
    list_filter   = ['category', 'frequency', 'active']
    search_fields = ['code', 'name']
    inlines       = [QualityFormFieldInline]


@admin.register(QualityFormRecord)
class QualityFormRecordAdmin(admin.ModelAdmin):
    list_display  = ['form_type', 'record_date', 'record_time', 'shift', 'status', 'filled_by']
    list_filter   = ['status', 'form_type']
    date_hierarchy = 'record_date'


admin.site.register(LotQualityRecord)
admin.site.register(QualityControlPoint)
admin.site.register(QualityAttachment)
admin.site.register(HACCPProcess)
admin.site.register(CriticalControlPoint)
admin.site.register(QualityFormField)
admin.site.register(QualityFormAnswer)
