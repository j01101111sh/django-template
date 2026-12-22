"""The admin form for a new invite."""

from datetime import timedelta

from django import forms

from accounts.models import Invite


class InviteForm(forms.ModelForm):  # ty: ignore[missing-type-argument]  # not subscriptable at runtime
    """Asks how long the link works, instead of for a date and time."""

    lifetime = forms.TypedChoiceField(
        label="Works for",
        choices=[(1, "1 day"), (7, "7 days"), (30, "30 days"), (365, "1 year")],
        coerce=lambda days: timedelta(days=int(days)),
        initial=7,
    )

    class Meta:
        """Offer what staff can choose."""

        model = Invite
        fields = ("note", "max_uses")
