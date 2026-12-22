"""The sign-up form."""

from django.contrib.auth.forms import UserCreationForm

from users.models import CustomUser


class CustomUserCreationForm(UserCreationForm[CustomUser]):
    """Creates an account with its profile fields."""

    class Meta:
        """Offer the account and profile fields."""

        model = CustomUser
        fields = ("username", "email", "bio", "location", "website")
