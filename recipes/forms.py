from django import forms
from .models import Recipe, RecipeLine
class RecipeForm(forms.ModelForm):
    class Meta: model=Recipe; fields='__all__'
class RecipeLineForm(forms.ModelForm):
    class Meta: model=RecipeLine; exclude=['recipe']
