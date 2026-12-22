"""The page that creates the first administrator."""

from typing import Any, override

from django.contrib import messages
from django.http import HttpRequest, HttpResponse, HttpResponseRedirect
from django.urls import reverse_lazy
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from django.views.generic import FormView

from accounts.forms import SetupForm
from accounts.services.first_admin import (
    InvalidSetupLinkError,
    claim_first_admin,
    setup_link_works,
)
from accounts.views.invalid_link import invalid_link


@method_decorator(never_cache, name="dispatch")
class SetupView(FormView):  # ty: ignore[missing-type-argument]  # not subscriptable at runtime
    """Works once, with the link from ``manage.py create_setup_link``."""

    form_class = SetupForm
    success_url = reverse_lazy("login")
    template_name = "registration/setup.html"

    @override
    def dispatch(
        self,
        request: HttpRequest,
        *args: Any,
        **kwargs: Any,
    ) -> HttpResponse:
        """Refuse a link that does not work, before showing or reading the form."""
        if not setup_link_works(kwargs["token"]):
            return invalid_link(request)
        return super().dispatch(request, *args, **kwargs)

    @override
    def form_valid(self, form: SetupForm) -> HttpResponse:
        """Create the administrator, unless someone else just did."""
        try:
            claim_first_admin(self.kwargs["token"], form.save(commit=False))
        except InvalidSetupLinkError:
            return invalid_link(self.request)
        messages.success(self.request, "The administrator was created. Log in with it.")
        return HttpResponseRedirect(self.get_success_url())
