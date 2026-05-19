from django.contrib import admin
from .models import PurchaseOrder, PurchaseOrderLine, POReceipt, POReceiptLine

class POLineInline(admin.TabularInline):
    model = PurchaseOrderLine
    extra = 0

@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = ['number', 'supplier', 'warehouse', 'status', 'order_date']
    list_filter = ['status']
    inlines = [POLineInline]
