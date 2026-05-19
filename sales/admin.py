from django.contrib import admin
from .models import Customer, SalesOrder, SalesOrderLine

class SOLineInline(admin.TabularInline):
    model = SalesOrderLine
    extra = 0

@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ['code', 'name', 'tax_id', 'active']
    search_fields = ['code', 'name', 'tax_id']

@admin.register(SalesOrder)
class SalesOrderAdmin(admin.ModelAdmin):
    list_display = ['number', 'customer', 'status', 'order_date']
    list_filter = ['status']
    inlines = [SOLineInline]
