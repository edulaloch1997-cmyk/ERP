from django.urls import path
from . import views

app_name = 'maintenance'
urlpatterns = [
    path('plans/',                         views.MaintenancePlanListView.as_view(),   name='plan-list'),
    path('plans/new/',                     views.MaintenancePlanCreateView.as_view(), name='plan-create'),
    path('plans/<int:pk>/edit/',           views.MaintenancePlanUpdateView.as_view(), name='plan-update'),
    path('plans/<int:pk>/generate/',       views.plan_generate_orders,               name='plan-generate'),
    path('workorders/',                    views.WorkOrderListView.as_view(),         name='workorder-list'),
    path('workorders/new/',                views.WorkOrderCreateView.as_view(),       name='workorder-create'),
    path('workorders/<int:pk>/',           views.workorder_detail,                   name='workorder-detail'),
    path('workorders/<int:pk>/edit/',      views.WorkOrderUpdateView.as_view(),       name='workorder-update'),
    path('gantt/',                         views.gantt_view,                         name='gantt'),
]
