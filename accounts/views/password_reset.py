"""The pages for asking for a reset link by email."""

from typing import Any, override

from django.contrib.auth.forms import PasswordResetForm
from django.forms import Form
from django.http import Http404, HttpRequest, HttpResponse
from django.urls import reverse_lazy
from django.views.generic import FormView, TemplateView
from django.views.generic.base import View

from accounts.services.reset_email import email_reset_enabled, email_reset_links


class EmailResetMixin(View):
    """Hides a page while the site cannot send mail."""

    @override
    def dispatch(
        self,
        request: HttpRequest,
        *args: Any,
        **kwargs: Any,
    ) -> HttpResponse:
        """Answer 404 without a mail server."""
        if not email_reset_enabled():
            raise Http404
        return super().dispatch(request, *args, **kwargs)


class PasswordResetView(EmailResetMixin, FormView):  # ty: ignore[missing-type-argument]  # not subscriptable at runtime
    """Take an address, and email a link if an account uses it."""

    form_class = PasswordResetForm
    template_name = "registration/password_reset.html"
    success_url = reverse_lazy("password_reset_done")

    @override
    def form_valid(self, form: Form) -> HttpResponse:
        """Send the link, and answer the same whether or not there was an account."""
        email_reset_links(form.cleaned_data["email"], self.request)
        return super().form_valid(form)


class PasswordResetDoneView(EmailResetMixin, TemplateView):
    """Say that a link is on its way, if there is an account."""

    template_name = "registration/password_reset_done.html"
