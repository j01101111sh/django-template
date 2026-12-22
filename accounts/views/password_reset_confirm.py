"""The page that a reset link opens."""

from typing import Any, override

from django.contrib import messages
from django.contrib.auth.views import (
    PasswordResetConfirmView as DjangoPasswordResetConfirmView,
)
from django.db import transaction
from django.http import HttpResponse
from django.urls import reverse_lazy

from accounts.models import AccountEventKind
from accounts.services.account_notices import tell_password_changed
from accounts.services.audit_log import record_event
from accounts.services.login_throttle import clear_failures


class PasswordResetConfirmView(DjangoPasswordResetConfirmView):
    """Choose a new password, or read that the link no longer works."""

    template_name = "registration/password_reset_confirm.html"
    success_url = reverse_lazy("login")

    @override
    def form_valid(self, form: Any) -> HttpResponse:
        """Save the password, and end a lockout that the old one caused."""
        with transaction.atomic():
            response = super().form_valid(form)
            record_event(
                AccountEventKind.PASSWORD_RESET,
                user_id=self.user.pk,
                request=self.request,
            )
            tell_password_changed(form.user)
        clear_failures(self.user.get_username())
        messages.success(
            self.request,
            "Your password has been changed. Log in with it.",
        )
        return response
