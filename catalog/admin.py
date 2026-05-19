from django.contrib import admin
from .models import Unit, Category, Supplier, Product, AssetType
admin.site.register([Unit, Category, Supplier, Product, AssetType])
