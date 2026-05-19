from django.contrib import admin
from .models import MaintenancePlan, MaintenanceWorkOrder, MaintenanceAttachment
admin.site.register([MaintenancePlan, MaintenanceWorkOrder, MaintenanceAttachment])
