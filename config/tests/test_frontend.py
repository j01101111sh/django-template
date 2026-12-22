"""Tests for the base template."""

import re

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class FrontendTests(TestCase):
    """Unit tests for frontend template rendering and static asset inclusion."""

    def test_base_template_includes_theme_scripts(self) -> None:
        """Test that the base template includes the necessary JS and CSS for dark mode."""
        response = self.client.get(reverse("splash"))

        assert response.status_code == 200

        content = response.content.decode("utf-8")

        # Check for Bootstrap Icons
        assert "bootstrap-icons.css" in content

        # Check for Theme JS
        # Use regex to handle both standard filenames (dev) and hashed filenames (CI/prod)
        # Matches: js/theme.js OR js/theme.1234abcd.js
        assert re.search(r"js/theme(\.[a-f0-9]+)?\.js", content)

        # Check for inline script for FOUC prevention
        assert "data-bs-theme" in content

    def test_navbar_includes_toggle(self) -> None:
        """Test that the navbar includes the theme toggle button."""
        response = self.client.get(reverse("splash"))
        assert response.status_code == 200
        content = response.content.decode("utf-8")

        # Check for the button ID
        assert 'id="theme-toggle"' in content
