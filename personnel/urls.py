from django.urls import path
from . import views

app_name = 'personnel'
urlpatterns = [
    # Employees
    path('',                          views.EmployeeListView.as_view(),    name='employee_list'),
    path('new/',                      views.EmployeeCreateView.as_view(),  name='employee_create'),
    path('<int:pk>/',                 views.employee_detail,               name='employee_detail'),
    path('<int:pk>/edit/',            views.EmployeeUpdateView.as_view(),  name='employee_update'),
    # Departments
    path('departamentos/',            views.DepartmentListView.as_view(),  name='department_list'),
    path('departamentos/new/',        views.DepartmentCreateView.as_view(),name='department_create'),
    path('departamentos/<int:pk>/',   views.DepartmentUpdateView.as_view(),name='department_update'),
    # Job Positions
    path('cargos/',                   views.JobPositionListView.as_view(), name='position_list'),
    path('cargos/new/',               views.JobPositionCreateView.as_view(),name='position_create'),
    path('cargos/<int:pk>/',          views.JobPositionUpdateView.as_view(),name='position_update'),
]
