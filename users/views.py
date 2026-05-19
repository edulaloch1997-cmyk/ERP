from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DetailView
from core.mixins import PageTitleMixin
from .models import User
from .forms import UserCreateForm, UserUpdateForm


class AdminRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return self.request.user.is_superuser or self.request.user.is_staff


class UserListView(AdminRequiredMixin, ListView):
    model = User
    template_name = 'users/user_list.html'


class UserCreateView(AdminRequiredMixin, PageTitleMixin, CreateView):
    model = User
    form_class = UserCreateForm
    template_name = 'common/form.html'
    success_url = reverse_lazy('users:user_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f'Usuario {self.object.username} creado.')
        return response


class UserUpdateView(AdminRequiredMixin, PageTitleMixin, UpdateView):
    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        from users.models import MODULE_CHOICES
        from warehouses.models import Warehouse
        ctx['module_choices'] = MODULE_CHOICES
        ctx['warehouses'] = Warehouse.objects.filter(active=True).order_by('code')
        ctx['selected_modules'] = self.object.allowed_modules if self.object else []
        return ctx

    def form_valid(self, form):
        response = super().form_valid(form)
        # Save module permissions
        mods = self.request.POST.getlist('allowed_modules')
        self.object.allowed_modules = mods
        self.object.save(update_fields=['allowed_modules'])
        # Save warehouse permissions
        wh_ids = self.request.POST.getlist('allowed_warehouses')
        self.object.allowed_warehouses.set(wh_ids)
        return response
    model = User
    form_class = UserUpdateForm
    template_name = 'common/form.html'
    success_url = reverse_lazy('users:user_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, f'Usuario {self.object.username} actualizado.')
        return response


class UserDetailView(AdminRequiredMixin, DetailView):
    model = User
    template_name = 'users/user_detail.html'
