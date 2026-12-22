"""The landing page."""

from django.views.generic import TemplateView


class SplashView(TemplateView):
    """Show the landing page."""

    template_name = "splash.html"
