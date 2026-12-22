"""The sign-up form."""

from django.contrib.auth.forms import UserCreationForm

from accounts.models import User


class UserCreateForm(UserCreationForm[User]):
    """Creates an account with its profile fields."""

    class Meta:
        """Offer the account and profile fields."""

        model = User
        fields = ("username", "email", "bio", "location", "website")
