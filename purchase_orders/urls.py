from django.urls import path
from . import views

app_name = 'purchase_orders'
urlpatterns = [
    path('', views.POListView.as_view(), name='po_list'),
    path('new/', views.POCreateView.as_view(), name='po_create'),
    path('<int:pk>/', views.po_detail, name='po_detail'),
    path('<int:pk>/edit/', views.POUpdateView.as_view(), name='po_update'),
]
