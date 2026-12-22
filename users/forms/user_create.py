from django.contrib.auth.forms import UserCreationForm

from users.models import CustomUser


class CustomUserCreationForm(UserCreationForm[CustomUser]):
    class Meta:
        model = CustomUser
        fields = ("username", "email", "bio", "location", "website")
