from django.db import models

class Recipe(models.Model):
    code = models.CharField(max_length=30, unique=True)
    product = models.ForeignKey('catalog.Product', on_delete=models.PROTECT, related_name='recipes')
    version = models.CharField(max_length=20, default='1')
    active = models.BooleanField(default=True)
    def __str__(self): return f"{self.code} - {self.product}"

class RecipeLine(models.Model):
    recipe = models.ForeignKey(Recipe, on_delete=models.CASCADE, related_name='lines')
    component = models.ForeignKey('catalog.Product', on_delete=models.PROTECT)
    quantity = models.DecimalField(max_digits=14, decimal_places=3)
    storage = models.ForeignKey('warehouses.Storage', null=True, blank=True, on_delete=models.PROTECT)
