"""Tests for the base layout."""

import re
from pathlib import Path

import pytest
from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class FrontendTests(TestCase):
    """What every page loads and shows."""

    def test_base_template_includes_theme_scripts(self) -> None:
        """The theme is applied by a blocking script, before the stylesheet."""
        response = self.client.get(reverse("splash"))

        assert response.status_code == 200

        content = response.content.decode("utf-8")
        script = content.index('<script src="/static/dist/assets/head-')
        assert script < content.index('<link rel="stylesheet"')
        assert '<script type="module" src="/static/dist/assets/main-' in content

    def test_navbar_includes_toggle(self) -> None:
        """Test that the navbar includes the theme toggle button."""
        response = self.client.get(reverse("splash"))
        assert response.status_code == 200
        content = response.content.decode("utf-8")

        # Check for the button ID
        assert 'id="theme-toggle"' in content

    def test_messages_become_toasts(self) -> None:
        """A message is shown once, as a toast of its level."""
        user = User.objects.create_user("ada", password="pw")  # nosec B106  # test user
        self.client.force_login(user)
        response = self.client.post(
            reverse("profile_edit"),
            {"bio": "Hi", "location": "", "website": ""},
            follow=True,
        )
        self.assertContains(response, "border-l-success")
        self.assertContains(response, "Your profile has been updated successfully.")

    @pytest.mark.usefixtures("open_registration")
    def test_form_errors_are_tied_to_their_field(self) -> None:
        """Every id in ``aria-describedby`` exists, so errors are read out."""
        response = self.client.post(reverse("signup"), {"username": "bad name"})
        content = response.content.decode("utf-8")
        described = " ".join(re.findall(r'aria-describedby="([^"]+)"', content)).split()
        assert "id_username_error" in described
        for element_id in described:
            assert f'id="{element_id}"' in content


@pytest.mark.parametrize(
    ("pattern", "reason"),
    [
        (r"<script(?![^>]*\bsrc=)", "an inline script"),
        (r"<style\b|\sstyle=", "an inline style"),
        (r"""(?:src|href)=["'](?:https?:)?//""", "a file or link on another site"),
    ],
)
def test_templates_work_under_a_strict_policy(pattern: str, reason: str) -> None:
    """No template needs inline code or another host."""
    root = Path(settings.BASE_DIR) / "templates"
    offenders = [
        str(path.relative_to(root))
        for path in root.rglob("*.html")
        if re.search(pattern, path.read_text(encoding="utf-8"))
    ]
    assert not offenders, f"{reason} in {offenders}"
