from django.contrib import admin
from .models import NumberSequence, MovementType, Lot, StockBalance, InventoryMovement, InventoryDocument, InventoryDocumentLine

admin.site.register(NumberSequence)
admin.site.register(MovementType)
admin.site.register(Lot)
admin.site.register(StockBalance)
admin.site.register(InventoryMovement)
admin.site.register(InventoryDocument)
admin.site.register(InventoryDocumentLine)
