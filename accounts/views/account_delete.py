"""The page for deleting your own account."""

from typing import Any, override

from django.contrib import messages
from django.contrib.auth import logout
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponse
from django.urls import reverse_lazy
from django.views.generic import FormView

from accounts.forms import AccountDeleteForm
from accounts.services.account_deletion import AccountDeletionError, delete_account


class AccountDeleteView(LoginRequiredMixin, FormView):  # ty: ignore[missing-type-argument]  # not subscriptable at runtime
    """Say what will be deleted, and delete it once the password is confirmed."""

    form_class = AccountDeleteForm
    template_name = "accounts/user_delete.html"
    success_url = reverse_lazy("splash")

    @override
    def get_form_kwargs(self) -> dict[str, Any]:
        """Give the form the signed-in user."""
        return {**super().get_form_kwargs(), "user": self.request.user}

    @override
    def form_valid(self, form: AccountDeleteForm) -> HttpResponse:
        """Delete the account and end the session, or show why it has to stay."""
        try:
            delete_account(form.user, self.request)
        except AccountDeletionError as error:
            form.add_error(None, str(error))
            return self.form_invalid(form)
        logout(self.request)
        messages.success(self.request, "Your account has been deleted.")
        return super().form_valid(form)
