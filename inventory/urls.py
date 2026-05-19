from django.urls import path
from . import views
from .views_migo import (
    MigoView,
    migo_get_storages, migo_get_locations, migo_get_lots,
    migo_get_storages_v2, migo_get_locations_v2, migo_get_lots_v2,
)

app_name = 'inventory'
urlpatterns = [
    # MIGO — Goods movements transaction
    path('migo/',                       MigoView.as_view(),              name='migo'),
    path('migo/storages/',              migo_get_storages,               name='migo_storages'),
    path('migo/locations/',             migo_get_locations,              name='migo_locations'),
    path('migo/lots/',                  migo_get_lots,                   name='migo_lots'),
    # v2 smart endpoints (stock-aware)
    path('migo/storages2/',             migo_get_storages_v2,            name='migo_storages2'),
    path('migo/locations2/',            migo_get_locations_v2,           name='migo_locations2'),
    path('migo/lots2/',                 migo_get_lots_v2,                name='migo_lots2'),
    # Movement types
    path('movement-types/',             views.MovementTypeListView.as_view(),   name='movement_type_list'),
    path('movement-types/new/',         views.MovementTypeCreateView.as_view(), name='movement_type_create'),
    path('movement-types/<int:pk>/edit/',views.MovementTypeUpdateView.as_view(),name='movement_type_update'),
    # Lots
    path('lots/',                       views.LotListView.as_view(),     name='lot_list'),
    path('lots/new/',                   views.LotCreateView.as_view(),   name='lot_create'),
    path('lots/<int:pk>/edit/',         views.LotUpdateView.as_view(),   name='lot_update'),
    # Movements (free entry)
    path('movements/',                  views.MovementListView.as_view(),  name='movement_list'),
    path('movements/create/',           views.MovementCreateView.as_view(),name='movement_create'),
    # Stock
    path('stock/',                      views.StockListView.as_view(),   name='stock_list'),
    path('stock/fefo/',                 views.fefo_suggestion,           name='fefo_suggestion'),
    # Inventory documents
    path('inventory-documents/',                views.InventoryDocumentListView.as_view(),  name='inventory_document_list'),
    path('inventory-documents/new/',            views.InventoryDocumentCreateView.as_view(),name='inventory_document_create'),
    path('inventory-documents/<int:pk>/',       views.inventory_document_detail,            name='inventory_document_detail'),
]
