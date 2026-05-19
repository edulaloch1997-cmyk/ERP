from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.views.generic import TemplateView
from django.db.models import Sum, Count
from django.utils import timezone

from inventory.models import StockBalance, InventoryMovement, Lot, InventoryDocument
from quality.models import LotQualityRecord
from maintenance.models import MaintenancePlan, MaintenanceWorkOrder


class DashboardPortalView(LoginRequiredMixin, PermissionRequiredMixin, TemplateView):
    template_name = 'dashboards/dashboard_home.html'
    permission_required = 'dashboards.view_dashboard_portal'


class InventoryDashboardView(LoginRequiredMixin, PermissionRequiredMixin, TemplateView):
    template_name = 'dashboards/inventory_dashboard.html'
    permission_required = 'dashboards.view_inventory_dashboard'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        today = timezone.localdate()
        # FIXED: correct field name is expiry_date (not expiration_date)
        stock_by_wh = list(
            StockBalance.objects.select_related('warehouse')
            .values('warehouse__name')
            .annotate(quantity=Sum('quantity'))
            .order_by('warehouse__name')
        )
        mov_by_type = list(
            InventoryMovement.objects.select_related('movement_type')
            .values('movement_type__code', 'movement_type__name')
            .annotate(total=Count('id'))
            .order_by('-total')[:15]
        )
        expiring_soon = list(
            Lot.objects.select_related('product')
            .filter(
                status__in=['AVAILABLE', 'BLOCKED', 'QUARANTINE'],
                expiry_date__gte=today,
                expiry_date__lte=today.replace(day=today.day + 30) if today.day <= 1 else today
            )
            .values('product__name')
            .annotate(total=Count('id'))
            .order_by('expiry_date')[:12]
        )
        context.update({
            'stock_count': StockBalance.objects.count(),
            'movement_count': InventoryMovement.objects.count(),
            'expired_lots': Lot.objects.filter(expiry_date__lt=today).count(),
            'inventory_docs_open': InventoryDocument.objects.exclude(status='POSTED').count(),
            'dashboard_stock_by_wh': [
                {'warehouse': row['warehouse__name'] or 'Sin bodega', 'quantity': float(row['quantity'] or 0)}
                for row in stock_by_wh
            ],
            'dashboard_movements_by_type': [
                {'code': row['movement_type__code'], 'name': row['movement_type__name'], 'total': row['total']}
                for row in mov_by_type
            ],
            'dashboard_expiring': [
                {'product': row['product__name'], 'total': row['total']}
                for row in expiring_soon
            ],
        })
        return context


class QualityDashboardView(LoginRequiredMixin, PermissionRequiredMixin, TemplateView):
    template_name = 'dashboards/quality_dashboard.html'
    permission_required = 'dashboards.view_quality_dashboard'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'quality_record_count': LotQualityRecord.objects.count(),
            'quality_by_status': list(
                LotQualityRecord.objects.values('status').annotate(total=Count('id')).order_by('-total')
            ),
        })
        return context


class MaintenanceDashboardView(LoginRequiredMixin, PermissionRequiredMixin, TemplateView):
    template_name = 'dashboards/maintenance_dashboard.html'
    permission_required = 'dashboards.view_maintenance_dashboard'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update({
            'plan_count': MaintenancePlan.objects.count(),
            'workorder_count': MaintenanceWorkOrder.objects.count(),
            'workorders_by_status': list(
                MaintenanceWorkOrder.objects.values('status').annotate(total=Count('id')).order_by('-total')
            ),
        })
        return context
