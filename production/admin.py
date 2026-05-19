from django.contrib import admin
from .models import BOM, BOMLine, ProductionOrder, ProductionConfirmation

class BOMLineInline(admin.TabularInline):
    model = BOMLine; extra = 0

@admin.register(BOM)
class BOMAdmin(admin.ModelAdmin):
    list_display = ['code', 'product', 'version', 'base_qty', 'active']
    inlines = [BOMLineInline]

@admin.register(ProductionOrder)
class ProductionOrderAdmin(admin.ModelAdmin):
    list_display = ['number', 'product', 'target_qty', 'produced_qty', 'status']
    list_filter = ['status']
