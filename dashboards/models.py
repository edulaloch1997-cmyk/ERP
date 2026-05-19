from django.db import models


class DashboardAccess(models.Model):
    """Anchor model to expose auth permissions for dashboard access."""
    code = models.CharField(max_length=30, unique=True)
    name = models.CharField(max_length=100)

    class Meta:
        verbose_name = 'Dashboard access'
        verbose_name_plural = 'Dashboard access'
        permissions = [
            ('view_dashboard_portal', 'Can view dashboard portal'),
            ('view_inventory_dashboard', 'Can view inventory dashboard'),
            ('view_quality_dashboard', 'Can view quality dashboard'),
            ('view_maintenance_dashboard', 'Can view maintenance dashboard'),
        ]

    def __str__(self):
        return f'{self.code} - {self.name}'
