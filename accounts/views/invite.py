"""The page that an invite link opens."""

from typing import Any, override

from django.http import HttpRequest, HttpResponse, HttpResponseRedirect
from django.urls import reverse_lazy
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from django.views.generic import FormView

from accounts.forms import UserCreateForm
from accounts.services.invites import InvalidInviteError, invite_works, redeem_invite
from accounts.services.registration import invites_allowed
from accounts.views.invalid_link import invalid_link
from accounts.views.registration_closed import registration_closed


@method_decorator(never_cache, name="dispatch")
class InviteView(FormView):  # ty: ignore[missing-type-argument]  # not subscriptable at runtime
    """Create an account with an invite, then send the visitor to log in."""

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
        """Refuse a link that does not work, before showing or reading the form."""
        if not invites_allowed():
            return registration_closed(request)
        if not invite_works(kwargs["token"]):
            return invalid_link(request)
        return super().dispatch(request, *args, **kwargs)

    @override
    def form_valid(self, form: UserCreateForm) -> HttpResponse:
        """Create the account, unless someone else just took the last use."""
        try:
            redeem_invite(self.kwargs["token"], form.save(commit=False))
        except InvalidInviteError:
            return invalid_link(self.request)
        return HttpResponseRedirect(self.get_success_url())
