from django.urls import path
from .views import DashboardPortalView, InventoryDashboardView, QualityDashboardView, MaintenanceDashboardView

app_name = 'dashboards'

urlpatterns = [
    path('', DashboardPortalView.as_view(), name='home'),
    path('inventory/', InventoryDashboardView.as_view(), name='inventory'),
    path('quality/', QualityDashboardView.as_view(), name='quality'),
    path('maintenance/', MaintenanceDashboardView.as_view(), name='maintenance'),
]
