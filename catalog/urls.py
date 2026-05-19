from django.urls import path
from . import views
from .views import product_search_api

app_name = 'catalog'
urlpatterns = [
    # Units
    path('units/',               views.UnitListView.as_view(),    name='unit_list'),
    path('units/new/',           views.UnitCreateView.as_view(),  name='unit_create'),
    path('units/<int:pk>/edit/', views.UnitUpdateView.as_view(),  name='unit_update'),
    # Categories
    path('categories/',               views.CategoryListView.as_view(),   name='category_list'),
    path('categories/new/',           views.CategoryCreateView.as_view(), name='category_create'),
    path('categories/<int:pk>/edit/', views.CategoryUpdateView.as_view(), name='category_update'),
    # Asset types
    path('asset-types/',               views.AssetTypeListView.as_view(),   name='assettype_list'),
    path('asset-types/new/',           views.AssetTypeCreateView.as_view(), name='assettype_create'),
    path('asset-types/<int:pk>/edit/', views.AssetTypeUpdateView.as_view(), name='assettype_update'),
    # Suppliers
    path('suppliers/',               views.SupplierListView.as_view(),   name='supplier_list'),
    path('suppliers/new/',           views.SupplierCreateView.as_view(), name='supplier_create'),
    path('suppliers/<int:pk>/',      views.SupplierDetailView.as_view(), name='supplier_detail'),
    path('suppliers/<int:pk>/edit/', views.SupplierUpdateView.as_view(), name='supplier_update'),
    # Unit conversions
    path('units/conversions/',               views.UnitConversionListView.as_view(),   name='conversion_list'),
    path('units/conversions/new/',           views.UnitConversionCreateView.as_view(), name='conversion_create'),
    path('units/conversions/<int:pk>/edit/', views.UnitConversionUpdateView.as_view(), name='conversion_update'),
    path('units/conversions/<int:pk>/del/',  views.UnitConversionDeleteView.as_view(), name='conversion_delete'),
    # Material substitutes
    path('products/<int:pk>/substitutes/new/', views.MaterialSubstituteCreateView.as_view(), name='substitute_create'),
    path('substitutes/<int:pk>/del/',          views.MaterialSubstituteDeleteView.as_view(), name='substitute_delete'),
    # Products — MM01/MM02/MM03
    path('search/', product_search_api, name='product_search'),
    path('products/',               views.ProductListView.as_view(), name='product_list'),
    path('products/new/',           views.product_create,            name='product_create'),  # MM01
    path('products/<int:pk>/',      views.product_detail,            name='product_detail'),  # MM03
    path('products/<int:pk>/edit/', views.product_edit,              name='product_update'),  # MM02
]
