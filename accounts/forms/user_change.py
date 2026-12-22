"""The profile edit form."""

from django.contrib.auth.forms import UserChangeForm

from accounts.models import User


class UserProfileForm(UserChangeForm):
    """Lets a user edit their own profile."""

    class Meta:
        """Offer only the profile fields."""

        model = User
        fields = ("bio", "location", "website")
