from django.urls import path
from . import views

app_name = 'warehouses'
urlpatterns = [
    # Warehouses
    path('',                      views.WarehouseListView.as_view(),   name='warehouse_list'),
    path('new/',                  views.WarehouseCreateView.as_view(), name='warehouse_create'),
    path('<int:pk>/',             views.warehouse_detail,              name='warehouse_detail'),
    path('<int:pk>/edit/',        views.WarehouseUpdateView.as_view(), name='warehouse_update'),
    # Storages
    path('storages/',             views.StorageListView.as_view(),     name='storage_list'),
    path('storages/new/',         views.StorageCreateView.as_view(),   name='storage_create'),
    path('storages/<int:pk>/edit/',views.StorageUpdateView.as_view(),  name='storage_update'),
    # Locations
    path('locations/',            views.LocationListView.as_view(),    name='location_list'),
    path('locations/new/',        views.LocationCreateView.as_view(),  name='location_create'),
    path('locations/bulk/',       views.bulk_location_create,          name='location_bulk'),
    path('locations/<int:pk>/edit/',views.LocationUpdateView.as_view(),name='location_update'),
]
