from django.urls import path
from . import views

app_name = 'fixed_assets'
urlpatterns = [
    path('',              views.FixedAssetListView.as_view(),   name='list'),
    path('new/',          views.FixedAssetCreateView.as_view(), name='create'),
    path('<int:pk>/',     views.fixedasset_detail,              name='detail'),
    path('<int:pk>/edit/',views.FixedAssetUpdateView.as_view(), name='update'),
]
