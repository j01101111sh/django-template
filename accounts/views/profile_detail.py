"""The profile page."""

from typing import Any, override

from django.contrib.auth import get_user_model
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import DetailView

from accounts.services.profile_access import can_edit_profile


class UserDetailView(LoginRequiredMixin, DetailView):
    """Show one user's public profile to signed-in users."""

    model = get_user_model()
    slug_field = "username"
    slug_url_kwarg = "username"
    template_name = "accounts/user_detail.html"

    @override
    def get_context_data(self, **kwargs: object) -> dict[str, Any]:
        """Tell the template whether to offer editing."""
        context = super().get_context_data(**kwargs)
        context["can_edit_profile"] = can_edit_profile(
            self.request.user,
            context["object"],
        )
        return context
