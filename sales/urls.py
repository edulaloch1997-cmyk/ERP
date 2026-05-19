from django.urls import path
from . import views

app_name = 'sales'
urlpatterns = [
    path('customers/', views.CustomerListView.as_view(), name='customer_list'),
    path('customers/new/', views.CustomerCreateView.as_view(), name='customer_create'),
    path('customers/<int:pk>/edit/', views.CustomerUpdateView.as_view(), name='customer_update'),
    path('orders/', views.SOListView.as_view(), name='so_list'),
    path('orders/new/', views.SOCreateView.as_view(), name='so_create'),
    path('orders/<int:pk>/', views.so_detail, name='so_detail'),
    path('orders/<int:pk>/edit/', views.SOUpdateView.as_view(), name='so_update'),
]
