from django.contrib.auth.forms import UserCreationForm

from accounts.models import User


class UserCreateForm(UserCreationForm):
    """Creates an account, including the public profile fields."""

    class Meta:
        model = User
        fields = ("username", "email", "bio", "location", "website")
