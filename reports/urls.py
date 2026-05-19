from django.urls import path
from . import views

app_name = 'reports'
urlpatterns = [
    path('', views.ReportHubView.as_view(), name='hub'),
    path('stock/', views.StockReportView.as_view(), name='stock'),
    path('movements/', views.MovementReportView.as_view(), name='movements'),
    path('expiry/', views.ExpiryReportView.as_view(), name='expiry'),
]
