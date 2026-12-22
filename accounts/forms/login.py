"""The sign-in forms of the site and the admin."""

from typing import override

from django.contrib.admin.forms import AdminAuthenticationForm
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError

from accounts.services.client_ip import client_ip
from accounts.services.login_throttle import is_locked_out


class LockoutMessageMixin(AuthenticationForm):  # ty: ignore[missing-type-argument]  # not subscriptable at runtime
    """Says so when a sign-in was refused because of too many failures."""

    @override
    def get_invalid_login_error(self) -> ValidationError:
        """Return the lockout message during a lockout, else Django's own."""
        username = str(self.cleaned_data.get("username", ""))
        ip = client_ip(self.request) if self.request is not None else None
        if is_locked_out(username=username, ip=ip):
            return ValidationError(
                "Too many failed attempts. Wait a while, then try again.",
                code="locked_out",
            )
        return super().get_invalid_login_error()


class LoginForm(LockoutMessageMixin):
    """The site's sign-in form."""


class AdminLoginForm(LockoutMessageMixin, AdminAuthenticationForm):  # ty: ignore[missing-type-argument]  # not subscriptable at runtime
    """The admin's sign-in form."""
