from django.contrib import admin
from .models import Employee, EmployeeDocument, EPPDelivery, Department, JobPosition


class DocumentInline(admin.TabularInline):
    model = EmployeeDocument
    extra = 0
    fields = ['doc_type', 'title', 'date', 'file']


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display  = ['employee_code', 'last_name', 'first_name', 'warehouse', 'position', 'status', 'active']
    list_filter   = ['status', 'active', 'warehouse', 'department']
    search_fields = ['employee_code', 'first_name', 'last_name', 'tax_id']
    inlines       = [DocumentInline]


admin.site.register(Department)
admin.site.register(JobPosition)
admin.site.register(EmployeeDocument)
admin.site.register(EPPDelivery)
