from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register('products', views.ProductViewSet, basename='product')
router.register('suppliers', views.SupplierViewSet, basename='supplier')
router.register('warehouses', views.WarehouseViewSet, basename='warehouse')
router.register('lots', views.LotViewSet, basename='lot')
router.register('stock', views.StockBalanceViewSet, basename='stock')
router.register('movement-types', views.MovementTypeViewSet, basename='movement-type')
router.register('movements', views.InventoryMovementViewSet, basename='movement')
router.register('customers', views.CustomerViewSet, basename='customer')
router.register('purchase-orders', views.PurchaseOrderViewSet, basename='purchase-order')
router.register('sales-orders', views.SalesOrderViewSet, basename='sales-order')

urlpatterns = router.urls
