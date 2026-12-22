"""The page for changing your own password."""

from typing import Any, override

from django.contrib import messages
from django.contrib.auth.views import PasswordChangeView as DjangoPasswordChangeView
from django.db import transaction
from django.http import HttpResponse
from django.urls import reverse_lazy

from accounts.models import AccountEventKind
from accounts.services.account_notices import tell_password_changed
from accounts.services.audit_log import record_event


class PasswordChangeView(DjangoPasswordChangeView):
    """Ask for the old and a new password. Ends the user's other sessions."""

    template_name = "registration/password_change.html"
    success_url = reverse_lazy("profile_edit")

    @override
    def form_valid(self, form: Any) -> HttpResponse:
        """Save the password, then record and confirm it."""
        with transaction.atomic():
            response = super().form_valid(form)
            record_event(
                AccountEventKind.PASSWORD_CHANGED,
                user_id=self.request.user.pk,
                request=self.request,
            )
            tell_password_changed(form.user)
        messages.success(self.request, "Your password has been changed.")
        return response
