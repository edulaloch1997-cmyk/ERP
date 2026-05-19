"""
Reusable mixins for views.
"""
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponseForbidden


class PageTitleMixin:
    """Adds page_title to template context."""
    page_title = ''

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['page_title'] = self.page_title
        return ctx


class ModuleAccessMixin(LoginRequiredMixin):
    """
    Restricts view to users with access to a specific module.
    Set module_name = 'quality' on the view class.
    """
    module_name = None

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if self.module_name and hasattr(request.user, 'can_access_module'):
            if not request.user.can_access_module(self.module_name):
                return HttpResponseForbidden(
                    f'Sin acceso al módulo {self.module_name}. Contacta al administrador.'
                )
        return super().dispatch(request, *args, **kwargs)
