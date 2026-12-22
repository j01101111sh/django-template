"""The sign-up page."""

from django.urls import reverse_lazy
from django.views.generic import CreateView

from accounts.forms import UserCreateForm


class SignUpView(CreateView):
    """Create an account, then send the visitor to log in."""

    form_class = UserCreateForm
    success_url = reverse_lazy("login")
    template_name = "registration/signup.html"
