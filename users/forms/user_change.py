"""The profile edit form."""

from django.contrib.auth.forms import UserChangeForm

from users.models import CustomUser


class CustomUserChangeForm(UserChangeForm):
    """Lets a user edit their own profile."""

    class Meta:
        """Offer only the profile fields."""

        model = CustomUser
        fields = ("bio", "location", "website")
