from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User


class UserCreateForm(UserCreationForm):
    """Form for creating new users — includes password fields."""
    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'employee_code',
                  'is_active', 'is_staff', 'can_change_posting_date',
                  'allowed_warehouses', 'allowed_movement_types']
        widgets = {
            'allowed_warehouses':     forms.CheckboxSelectMultiple,
            'allowed_movement_types': forms.CheckboxSelectMultiple,
        }


class UserUpdateForm(forms.ModelForm):
    """Form for updating existing users — no password fields, no unique conflict."""
    new_password = forms.CharField(
        required=False, widget=forms.PasswordInput,
        label='Nueva contraseña (dejar en blanco para no cambiar)',
    )

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'employee_code',
                  'is_active', 'is_staff', 'can_change_posting_date',
                  'allowed_warehouses', 'allowed_movement_types']
        widgets = {
            'allowed_warehouses':     forms.CheckboxSelectMultiple,
            'allowed_movement_types': forms.CheckboxSelectMultiple,
        }

    def clean_username(self):
        username = self.cleaned_data['username']
        qs = User.objects.filter(username=username).exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError('Ya existe un usuario con ese nombre.')
        return username

    def save(self, commit=True):
        user = super().save(commit=False)
        pw = self.cleaned_data.get('new_password')
        if pw:
            user.set_password(pw)
        if commit:
            user.save()
            self.save_m2m()
        return user


# Alias for backward compat
UserForm = UserUpdateForm
