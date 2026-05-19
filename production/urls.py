from django.urls import path
from . import views

app_name = 'production'
urlpatterns = [
    # BOM
    path('bom/',                       views.BOMListView.as_view(),         name='bom_list'),
    path('bom/new/',                   views.BOMCreateView.as_view(),       name='bom_create'),
    path('bom/<int:pk>/',              views.bom_detail,                    name='bom_detail'),
    path('bom/<int:pk>/edit/',         views.BOMUpdateView.as_view(),       name='bom_update'),
    path('bom/<int:pk>/delete/',       views.bom_delete,                    name='bom_delete'),
    path('bom/<int:pk>/explosion/',    views.bom_explosion,                 name='bom_explosion'),
    # Production orders
    path('orders/',                    views.ProductionOrderListView.as_view(), name='order_list'),
    path('orders/new/',                views.ProductionOrderCreateView.as_view(), name='order_create'),
    path('orders/<int:pk>/',           views.order_detail,                  name='order_detail'),
    path('orders/<int:pk>/edit/',      views.ProductionOrderUpdateView.as_view(), name='order_update'),
    path('orders/<int:pk>/confirm/',   views.order_confirmation,            name='order_confirm'),
    # Simulation — single URL
    path('simulate/',                  views.simulation_view,               name='simulation'),
]
