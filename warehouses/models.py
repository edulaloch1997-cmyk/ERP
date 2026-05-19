from django.db import models

class Warehouse(models.Model):
    MGMT_CHOICES = [('IM', 'IM'), ('WMS', 'WMS')]
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=120)
    management_type = models.CharField(max_length=3, choices=MGMT_CHOICES, default='IM')
    active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.code} - {self.name}"

class Storage(models.Model):
    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, related_name='storages')
    code = models.CharField(max_length=20)
    name = models.CharField(max_length=120)
    is_production = models.BooleanField(default=False)
    is_reception = models.BooleanField(default=False)
    is_dispatch = models.BooleanField(default=False)
    is_quarantine = models.BooleanField(default=False)
    active = models.BooleanField(default=True)

    class Meta:
        unique_together = [('warehouse', 'code')]

    def __str__(self):
        return f"{self.warehouse.code}/{self.code} - {self.name}"

class Location(models.Model):
    storage = models.ForeignKey(Storage, on_delete=models.CASCADE, related_name='locations')
    code = models.CharField(max_length=40)
    aisle = models.CharField(max_length=20, blank=True)
    level = models.CharField(max_length=20, blank=True)
    position = models.CharField(max_length=20, blank=True)
    is_generic = models.BooleanField(default=False)
    active = models.BooleanField(default=True)

    class Meta:
        unique_together = [('storage', 'code')]

    def __str__(self):
        return f"{self.storage} / {self.code}"
