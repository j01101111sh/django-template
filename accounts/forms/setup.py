"""The form that creates the first administrator."""

from django.contrib.auth.forms import UserCreationForm

from accounts.models import User


class SetupForm(UserCreationForm[User]):
    """Asks only for what an administrator needs to sign in."""

    class Meta:
        """Offer the account fields."""

        model = User
        fields = ("username", "email")
