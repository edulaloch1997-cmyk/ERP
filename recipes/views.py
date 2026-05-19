from django.contrib.auth.mixins import LoginRequiredMixin
from core.mixins import PageTitleMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView
from .models import Recipe
from .forms import RecipeForm, RecipeLineForm

class RecipeListView(LoginRequiredMixin, ListView): model=Recipe; template_name='recipes/recipe_list.html'
class RecipeCreateView(LoginRequiredMixin, PageTitleMixin, CreateView): model=Recipe; form_class=RecipeForm; template_name='common/form.html'; success_url=reverse_lazy('recipes:recipe_list')
class RecipeUpdateView(LoginRequiredMixin, PageTitleMixin, UpdateView): model=Recipe; form_class=RecipeForm; template_name='common/form.html'; success_url=reverse_lazy('recipes:recipe_list')

def recipe_detail(request, pk):
    recipe = get_object_or_404(Recipe, pk=pk)
    if request.method == 'POST':
        form = RecipeLineForm(request.POST)
        if form.is_valid():
            line = form.save(commit=False); line.recipe = recipe; line.save(); return redirect('recipes:recipe_detail', pk=pk)
    else:
        form = RecipeLineForm()
    return render(request, 'recipes/recipe_detail.html', {'object': recipe, 'line_form': form})
