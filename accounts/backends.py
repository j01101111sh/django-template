"""The authentication backend."""

from typing import Any, override

from django.contrib.auth.backends import ModelBackend
from django.contrib.auth.base_user import AbstractBaseUser
from django.core.exceptions import PermissionDenied
from django.http import HttpRequest

from accounts.services.client_ip import client_ip
from accounts.services.login_throttle import is_locked_out


class ThrottledModelBackend(ModelBackend):
    """Django's own backend, except that it refuses sign-ins during a lockout.

    Being here rather than in a form, the limit covers every way to sign in, the
    admin's included. ``accounts.signals`` counts the failures.
    """

    @override
    def authenticate(
        self,
        request: HttpRequest | None,
        username: str | None = None,
        password: str | None = None,
        **kwargs: Any,
    ) -> AbstractBaseUser | None:
        """Return the user, or ``None`` if the details are wrong.

        Raises:
            PermissionDenied: During a lockout, even for the right password. Django
                turns it into a failed sign-in.
        """
        ip = client_ip(request) if request is not None else None
        if username is not None and is_locked_out(username=username, ip=ip):
            raise PermissionDenied
        return super().authenticate(request, username, password, **kwargs)  # ty: ignore[invalid-argument-type]  # Django allows None
