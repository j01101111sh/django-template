"""The profile edit form."""

from django import forms

from accounts.models import User


class UserProfileForm(forms.ModelForm):  # ty: ignore[missing-type-argument]  # not subscriptable at runtime
    """Lets a user edit their own profile."""

    class Meta:
        """Offer only the profile fields."""

        model = User
        fields = ("bio", "location", "website")
