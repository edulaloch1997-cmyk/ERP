from rest_framework import serializers
from catalog.models import Product, Supplier, Unit, Category
from inventory.models import StockBalance, InventoryMovement, Lot, MovementType
from warehouses.models import Warehouse, Storage, Location
from purchase_orders.models import PurchaseOrder, PurchaseOrderLine
from sales.models import Customer, SalesOrder, SalesOrderLine


class UnitSerializer(serializers.ModelSerializer):
    class Meta:
        model = Unit
        fields = ['id', 'code', 'name']


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'code', 'name']


class SupplierSerializer(serializers.ModelSerializer):
    class Meta:
        model = Supplier
        fields = ['id', 'code', 'tax_id', 'name', 'short_name', 'supplier_type', 'active']


class ProductSerializer(serializers.ModelSerializer):
    unit_code = serializers.CharField(source='unit.code', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)

    class Meta:
        model = Product
        fields = ['id', 'internal_code', 'barcode', 'name', 'category', 'category_name',
                  'unit', 'unit_code', 'product_type', 'controls_lot', 'controls_expiry',
                  'shelf_life_days', 'standard_cost', 'active']


class WarehouseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Warehouse
        fields = ['id', 'code', 'name', 'management_type', 'active']


class LotSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    is_expired = serializers.BooleanField(read_only=True)

    class Meta:
        model = Lot
        fields = ['id', 'product', 'product_name', 'lot_number', 'expiry_date',
                  'status', 'production_date', 'notes', 'is_expired']


class StockBalanceSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_code = serializers.CharField(source='product.internal_code', read_only=True)
    lot_number = serializers.CharField(source='lot.lot_number', read_only=True)
    lot_status = serializers.CharField(source='lot.status', read_only=True)
    expiry_date = serializers.DateField(source='lot.expiry_date', read_only=True)
    warehouse_code = serializers.CharField(source='warehouse.code', read_only=True)
    storage_code = serializers.CharField(source='storage.code', read_only=True)
    location_code = serializers.CharField(source='location.code', read_only=True)
    total_cost = serializers.SerializerMethodField()

    class Meta:
        model = StockBalance
        fields = ['id', 'product', 'product_code', 'product_name', 'lot', 'lot_number',
                  'lot_status', 'expiry_date', 'warehouse', 'warehouse_code',
                  'storage', 'storage_code', 'location', 'location_code',
                  'quantity', 'unit_cost', 'total_cost', 'blocked_for_count']

    def get_total_cost(self, obj):
        return float(obj.quantity * obj.unit_cost)


class MovementTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = MovementType
        fields = ['id', 'code', 'name', 'nature', 'affects_stock', 'active',
                  'requires_supplier', 'requires_unit_cost', 'requires_invoice_number']


class InventoryMovementSerializer(serializers.ModelSerializer):
    movement_type_code = serializers.CharField(source='movement_type.code', read_only=True)
    product_name = serializers.CharField(source='product.name', read_only=True)
    product_code = serializers.CharField(source='product.internal_code', read_only=True)
    lot_number = serializers.CharField(source='lot.lot_number', read_only=True)
    created_by_username = serializers.CharField(source='created_by.username', read_only=True)

    class Meta:
        model = InventoryMovement
        fields = ['id', 'material_document_number', 'posting_date', 'document_date',
                  'movement_type', 'movement_type_code', 'product', 'product_code',
                  'product_name', 'lot', 'lot_number', 'quantity', 'unit_cost', 'total_cost',
                  'reference', 'invoice_number', 'notes', 'created_by_username', 'created_at']


class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = ['id', 'code', 'tax_id', 'name', 'short_name', 'email', 'phone', 'active']


class PurchaseOrderLineSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    subtotal = serializers.DecimalField(max_digits=16, decimal_places=4, read_only=True)

    class Meta:
        model = PurchaseOrderLine
        fields = ['id', 'product', 'product_name', 'quantity_ordered', 'quantity_received',
                  'unit_price', 'subtotal', 'pending_quantity', 'notes']


class PurchaseOrderSerializer(serializers.ModelSerializer):
    supplier_name = serializers.CharField(source='supplier.name', read_only=True)
    warehouse_code = serializers.CharField(source='warehouse.code', read_only=True)
    lines = PurchaseOrderLineSerializer(many=True, read_only=True)
    total = serializers.DecimalField(max_digits=16, decimal_places=4, read_only=True)

    class Meta:
        model = PurchaseOrder
        fields = ['id', 'number', 'supplier', 'supplier_name', 'warehouse', 'warehouse_code',
                  'status', 'order_date', 'expected_date', 'notes', 'lines', 'total', 'created_at']


class SalesOrderLineSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)

    class Meta:
        model = SalesOrderLine
        fields = ['id', 'product', 'product_name', 'quantity_ordered', 'quantity_dispatched',
                  'unit_price', 'subtotal', 'pending_quantity', 'notes']


class SalesOrderSerializer(serializers.ModelSerializer):
    customer_name = serializers.CharField(source='customer.name', read_only=True)
    warehouse_code = serializers.CharField(source='warehouse.code', read_only=True)
    lines = SalesOrderLineSerializer(many=True, read_only=True)

    class Meta:
        model = SalesOrder
        fields = ['id', 'number', 'customer', 'customer_name', 'warehouse', 'warehouse_code',
                  'status', 'order_date', 'requested_date', 'notes', 'lines', 'total', 'created_at']
