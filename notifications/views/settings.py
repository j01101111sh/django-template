"""The page with a switch for each kind of notification."""

from typing import Any, override

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponse
from django.urls import reverse_lazy
from django.views.generic import FormView

from notifications.forms import NotificationSettingsForm


class NotificationSettingsView(LoginRequiredMixin, FormView):  # ty: ignore[missing-type-argument]  # not subscriptable at runtime
    """Let the signed-in person choose which kinds they get."""

    form_class = NotificationSettingsForm
    template_name = "notifications/settings.html"
    success_url = reverse_lazy("notifications:list")

    @override
    def get_form_kwargs(self) -> dict[str, Any]:
        """Show the signed-in person's own choices."""
        return {**super().get_form_kwargs(), "user": self.request.user}

    @override
    def form_valid(self, form: NotificationSettingsForm) -> HttpResponse:
        """Save the choices and say so."""
        form.save()
        messages.success(self.request, "Your notification settings are saved.")
        return super().form_valid(form)
