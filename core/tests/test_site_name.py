"""Tests for the site's display name."""

from pathlib import Path

from django.conf import settings
from django.test import TestCase
from django.urls import reverse

from core.services import runtime_settings


class SiteNameTests(TestCase):
    """The name shown to visitors comes only from ``SITE_NAME``."""

    def test_pages_show_the_setting(self) -> None:
        """The title, navigation bar and error pages use the setting, escaped."""
        runtime_settings.save("SITE_NAME", "Acme & Co")
        home = self.client.get(reverse("splash"))
        self.assertContains(home, "Welcome | Acme &amp; Co")
        self.assertContains(home, 'font-bold no-underline">Acme &amp; Co</a>')
        missing = self.client.get("/no-such-page/")
        self.assertContains(
            missing,
            "Page Not Found - Acme &amp; Co",
            status_code=404,
        )

    def test_pages_describe_themselves_with_the_setting(self) -> None:
        """A page without a description of its own uses the name, escaped."""
        runtime_settings.save("SITE_NAME", "Acme & Co")
        home = self.client.get(reverse("splash"))
        self.assertContains(
            home,
            '<meta name="description" content="Acme &amp; Co" />',
            html=True,
        )

    def test_no_placeholder_remains(self) -> None:
        """No template holds a name or filler text to replace by hand."""
        for path in (Path(settings.BASE_DIR) / "templates").rglob("*.html"):
            text = path.read_text(encoding="utf-8")
            for filler in ("[PROJECT NAME]", "one, two, three", "something for stuff"):
                with self.subTest(path=path.name, filler=filler):
                    assert filler not in text
