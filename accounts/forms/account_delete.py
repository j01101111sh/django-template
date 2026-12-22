"""The form that confirms deleting an account."""

from typing import Any

from django import forms
from django.core.exceptions import ValidationError

from accounts.models import User


class AccountDeleteForm(forms.Form):
    """Asks for the password, so that an unattended browser is not enough."""

    password = forms.CharField(
        label="Your password",
        strip=False,
        widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}),
    )

    def __init__(self, user: User, *args: Any, **kwargs: Any) -> None:  # noqa: ANN401  # passed on to Django as they are
        """Remember whose password to check."""
        super().__init__(*args, **kwargs)
        self.user = user

    def clean_password(self) -> str:
        """Refuse a password that is not the account's."""
        password = str(self.cleaned_data["password"])
        if not self.user.check_password(password):
            raise ValidationError("That is not your password.", code="wrong_password")
        return password
