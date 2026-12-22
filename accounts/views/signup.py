"""The sign-up page, for everyone."""

from typing import Any, override

from django.forms import BaseModelForm
from django.http import HttpRequest, HttpResponse
from django.urls import reverse_lazy
from django.views.generic import CreateView

from accounts.forms import UserCreateForm
from accounts.models import User
from accounts.services.registration import signup_allowed
from accounts.services.signup_throttle import take_signup
from accounts.views.registration_closed import registration_closed


class SignUpView(CreateView):
    """Create an account, then send the visitor to log in."""

    form_class = UserCreateForm
    success_url = reverse_lazy("login")
    template_name = "registration/signup.html"

    @override
    def dispatch(
        self,
        request: HttpRequest,
        *args: Any,
        **kwargs: Any,
    ) -> HttpResponse:
        """Refuse everyone unless registration is open."""
        if not signup_allowed():
            return registration_closed(request)
        return super().dispatch(request, *args, **kwargs)

    @override
    def form_valid(self, form: BaseModelForm[User]) -> HttpResponse:
        """Create the account, unless this address has created too many."""
        if take_signup(self.request):
            return super().form_valid(form)
        form.add_error(
            None,
            "Too many accounts were created from your network. Try again later.",
        )
        return self.render_to_response(self.get_context_data(form=form), status=429)
