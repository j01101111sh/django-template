"""The form with a switch for each kind of notification."""

from typing import Any

from django import forms

from accounts.models import User
from notifications.models import NotificationKind
from notifications.services.preferences import (
    enabled_kinds,
    kinds_for,
    save_enabled_kinds,
)


class NotificationSettingsForm(forms.Form):
    """Shows ``user`` a checkbox for each kind they can get."""

    def __init__(self, *args: Any, user: User, **kwargs: Any) -> None:  # noqa: ANN401  # passed on as they are
        """Add the checkboxes, ticked for the kinds that are on."""
        super().__init__(*args, **kwargs)
        self.user = user
        enabled = enabled_kinds(user)
        for kind in kinds_for(user):
            self.fields[kind.value] = forms.BooleanField(
                label=kind.label,
                required=False,
                initial=kind in enabled,
            )

    def save(self) -> None:
        """Save the choices."""
        save_enabled_kinds(
            self.user,
            {NotificationKind(name) for name, on in self.cleaned_data.items() if on},
        )
