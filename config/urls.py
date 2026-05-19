from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth_views
from inventory.views import HomeView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', HomeView.as_view(), name='home'),
    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='login', http_method_names=['get','post','head','options']), name='logout'),
    path('users/', include('users.urls')),
    path('warehouses/', include('warehouses.urls')),
    path('catalog/', include('catalog.urls')),
    path('inventory/', include('inventory.urls')),
    path('transfers/', include('transfers.urls')),
    path('recipes/', include('recipes.urls')),
    path('assets/', include('fixed_assets.urls')),
    path('quality/', include('quality.urls')),
    path('maintenance/', include('maintenance.urls')),
    path('imports/', include('imports_app.urls')),
    path('dashboards/', include('dashboards.urls')),
    path('compras/', include('purchase_orders.urls')),
    path('ventas/', include('sales.urls')),
    path('reportes/', include('reports.urls')),
    path('produccion/', include('production.urls')),
    path('personal/', include('personnel.urls')),
    path('api/v1/', include('api.urls')),
    path('api-auth/', include('rest_framework.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static('/templates_excel/', document_root=settings.BASE_DIR / 'templates_excel')
