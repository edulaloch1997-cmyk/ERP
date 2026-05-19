import django_filters
from rest_framework import viewsets, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Sum

from catalog.models import Product, Supplier, Unit, Category
from inventory.models import StockBalance, InventoryMovement, Lot, MovementType
from warehouses.models import Warehouse
from purchase_orders.models import PurchaseOrder
from sales.models import Customer, SalesOrder

from .serializers import (
    ProductSerializer, SupplierSerializer, UnitSerializer, CategorySerializer,
    WarehouseSerializer, LotSerializer, StockBalanceSerializer,
    MovementTypeSerializer, InventoryMovementSerializer,
    CustomerSerializer, PurchaseOrderSerializer, SalesOrderSerializer,
)


class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Product.objects.select_related('unit', 'category').filter(active=True)
    serializer_class = ProductSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['product_type', 'category', 'controls_lot', 'active']
    search_fields = ['internal_code', 'barcode', 'name']
    ordering_fields = ['internal_code', 'name']


class SupplierViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Supplier.objects.filter(active=True)
    serializer_class = SupplierSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ['code', 'name', 'tax_id']


class WarehouseViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Warehouse.objects.filter(active=True)
    serializer_class = WarehouseSerializer


class LotViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Lot.objects.select_related('product', 'supplier')
    serializer_class = LotSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['status', 'product']
    search_fields = ['lot_number', 'product__name', 'product__internal_code']

    @action(detail=False, methods=['get'], url_path='expired')
    def expired(self, request):
        """Listado rápido de lotes vencidos."""
        qs = self.get_queryset().filter(status='EXPIRED')
        serializer = self.get_serializer(qs, many=True)
        return Response(serializer.data)


class StockBalanceViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = StockBalance.objects.select_related(
        'product', 'lot', 'warehouse', 'storage', 'location'
    ).filter(quantity__gt=0)
    serializer_class = StockBalanceSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['warehouse', 'product', 'lot__status']
    search_fields = ['product__internal_code', 'product__name', 'lot__lot_number']

    @action(detail=False, methods=['get'], url_path='by-warehouse')
    def by_warehouse(self, request):
        """Stock agrupado por bodega."""
        qs = StockBalance.objects.filter(quantity__gt=0).values(
            'warehouse__code', 'warehouse__name'
        ).annotate(total_quantity=Sum('quantity')).order_by('warehouse__code')
        return Response(list(qs))

    @action(detail=False, methods=['get'], url_path='by-product')
    def by_product(self, request):
        """Stock agrupado por producto."""
        qs = StockBalance.objects.filter(quantity__gt=0).values(
            'product__internal_code', 'product__name'
        ).annotate(total_quantity=Sum('quantity')).order_by('product__name')
        return Response(list(qs))


class MovementTypeViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = MovementType.objects.filter(active=True).order_by('code')
    serializer_class = MovementTypeSerializer


class InventoryMovementViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = InventoryMovement.objects.select_related(
        'movement_type', 'product', 'lot', 'created_by'
    ).order_by('-posting_date', '-id')
    serializer_class = InventoryMovementSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['movement_type', 'product']
    search_fields = ['material_document_number', 'product__name',
                     'product__internal_code', 'lot__lot_number', 'reference']
    ordering_fields = ['posting_date', 'created_at']


class CustomerViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Customer.objects.filter(active=True)
    serializer_class = CustomerSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ['code', 'name', 'tax_id']


class PurchaseOrderViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = PurchaseOrder.objects.select_related('supplier', 'warehouse').prefetch_related('lines')
    serializer_class = PurchaseOrderSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['status', 'supplier', 'warehouse']
    search_fields = ['number', 'supplier__name']


class SalesOrderViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = SalesOrder.objects.select_related('customer', 'warehouse').prefetch_related('lines')
    serializer_class = SalesOrderSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ['status', 'customer', 'warehouse']
    search_fields = ['number', 'customer__name']
