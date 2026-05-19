from django.urls import path
from . import views

app_name = 'transfers'
urlpatterns = [
    path('',                    views.TransferListView.as_view(),  name='transfer_list'),
    path('new/',                views.TransferCreateView.as_view(),name='transfer_create'),
    path('<int:pk>/',           views.transfer_detail,             name='transfer_detail'),
    path('api/stock-search/',   views.stock_search_ajax,           name='stock_search'),
]
