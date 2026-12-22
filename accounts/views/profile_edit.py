"""The profile edit page."""

from typing import Any, override

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import QuerySet
from django.forms import BaseModelForm
from django.http import HttpResponse
from django.urls import reverse_lazy
from django.views.generic import UpdateView

from accounts.forms import UserProfileForm
from accounts.models import User


class UserUpdateView(LoginRequiredMixin, UpdateView):
    """Let the signed-in user edit their own profile."""

    model = get_user_model()
    form_class = UserProfileForm
    template_name = "accounts/user_edit.html"
    success_url = reverse_lazy("profile_edit")

    @override
    def get_object(self, queryset: QuerySet[Any] | None = None) -> Any:
        """Return the current user, ignoring any URL parameters."""
        return self.request.user

    @override
    def form_valid(self, form: BaseModelForm[User]) -> HttpResponse:
        """Save the profile and confirm it to the user."""
        messages.success(self.request, "Your profile has been updated successfully.")
        return super().form_valid(form)
