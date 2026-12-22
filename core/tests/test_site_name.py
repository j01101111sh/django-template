"""Tests for the site's display name."""

from pathlib import Path

from django.conf import settings
from django.test import TestCase, override_settings
from django.urls import reverse


class SiteNameTests(TestCase):
    """The name shown to visitors comes only from ``SITE_NAME``."""

    @override_settings(SITE_NAME="Acme & Co")
    def test_pages_show_the_setting(self) -> None:
        """The title, navigation bar and error pages use the setting, escaped."""
        home = self.client.get(reverse("splash"))
        self.assertContains(home, "Welcome | Acme &amp; Co")
        self.assertContains(home, 'href="/">Acme &amp; Co</a>')
        missing = self.client.get("/no-such-page/")
        self.assertContains(
            missing,
            "Page Not Found - Acme &amp; Co",
            status_code=404,
        )

    def test_no_placeholder_remains(self) -> None:
        """No template holds a name to replace by hand."""
        for path in (Path(settings.BASE_DIR) / "templates").rglob("*.html"):
            with self.subTest(path=path.name):
                self.assertNotIn("[PROJECT NAME]", path.read_text(encoding="utf-8"))
