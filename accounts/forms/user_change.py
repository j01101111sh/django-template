from django.contrib.auth.forms import UserChangeForm

from accounts.models import User


class UserProfileForm(UserChangeForm):
    """Lets people edit their own public profile."""

    class Meta:
        model = User
        fields = ("bio", "location", "website")
