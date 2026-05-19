from django.urls import path
from .views import *
app_name='recipes'
urlpatterns=[
    path('', RecipeListView.as_view(), name='recipe_list'),
    path('new/', RecipeCreateView.as_view(), name='recipe_create'),
    path('<int:pk>/edit/', RecipeUpdateView.as_view(), name='recipe_update'),
    path('<int:pk>/', recipe_detail, name='recipe_detail'),
]
