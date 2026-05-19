from django.urls import path
from . import views

app_name = 'imports'
urlpatterns = [
    path('', views.ImportHubView.as_view(), name='hub'),
    # Catálogo
    path('units/',       views.ImportUnitsView.as_view(),      name='units'),
    path('categories/',  views.ImportCategoriesView.as_view(), name='categories'),
    path('suppliers/',   views.ImportSuppliersView.as_view(),  name='suppliers'),
    path('products/',    views.ImportProductsView.as_view(),   name='products'),
    # Bodegas
    path('warehouses/',  views.ImportWarehousesView.as_view(), name='warehouses'),
    path('storages/',    views.ImportStoragesView.as_view(),   name='storages'),
    path('locations/',   views.ImportLocationsView.as_view(),  name='locations'),
    # Activos
    path('asset-types/', views.ImportAssetTypesView.as_view(), name='asset_types'),
    path('assets/',      views.ImportFixedAssetsView.as_view(),name='assets'),
    # Inventario
    path('lots/',        views.ImportLotsView.as_view(),       name='lots'),
    # Calidad
    path('quality/',     views.ImportQualityRecordsView.as_view(), name='quality'),
    # Mantención
    path('maint-plans/', views.ImportMaintenancePlansView.as_view(), name='maint_plans'),
    path('work-orders/', views.ImportWorkOrdersView.as_view(),       name='work_orders'),
    # Ventas
    path('customers/',   views.ImportCustomersView.as_view(), name='customers'),
    # Recetas
    path('recipes/',     views.ImportRecipesView.as_view(),   name='recipes'),
    # Usuarios
    path('users/',       views.ImportUsersView.as_view(),     name='users'),
]
