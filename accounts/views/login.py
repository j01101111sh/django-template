"""The sign-in page."""

from typing import Any, override

from django.contrib.auth.views import LoginView as DjangoLoginView

from accounts.forms import LoginForm
from accounts.services.reset_email import email_reset_enabled


class LoginView(DjangoLoginView):  # ty: ignore[missing-type-argument]  # not subscriptable at runtime
    """Sign in with a username and password."""

    authentication_form = LoginForm

    @override
    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        """Tell the template whether a reset link can be emailed."""
        context = super().get_context_data(
            email_reset_enabled=email_reset_enabled(),
            **kwargs,
        )
        # Django puts the host here, which would hide the site's own name.
        del context["site_name"]
        return context
