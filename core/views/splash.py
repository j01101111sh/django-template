from django.views.generic import TemplateView


class SplashView(TemplateView):
    """The home page."""

    template_name = "splash.html"
