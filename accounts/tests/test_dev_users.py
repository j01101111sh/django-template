"""Tests for the development accounts and the command that creates them."""

from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

COMMAND = "populate_dev_data"


class DevUsersTests(TestCase):
    """``populate_dev_data`` creates two accounts, in development only."""

    @override_settings(DEBUG=True)
    def test_creates_accounts_that_can_sign_in(self) -> None:
        """Both accounts work, and only ``admin`` is staff."""
        call_command(COMMAND, stdout=StringIO())
        users = get_user_model().objects
        admin = users.get(username="admin")
        dev = users.get(username="dev")
        assert admin.check_password("admin")
        assert admin.is_superuser
        assert dev.check_password("dev")
        assert not dev.is_staff

    @override_settings(DEBUG=True)
    def test_running_again_keeps_existing_accounts(self) -> None:
        """A second run adds nothing and leaves a changed password alone."""
        call_command(COMMAND, stdout=StringIO())
        dev = get_user_model().objects.get(username="dev")
        dev.set_password("changed")
        dev.save()
        output = StringIO()
        call_command(COMMAND, stdout=output)
        assert "Created" not in output.getvalue()
        assert get_user_model().objects.count() == 2
        dev.refresh_from_db()
        assert dev.check_password("changed")

    @override_settings(DEBUG=False)
    def test_refuses_outside_development(self) -> None:
        """With ``DEBUG`` off the command fails and creates no account."""
        with self.assertRaisesMessage(CommandError, "DEBUG"):
            call_command(COMMAND, stdout=StringIO())
        assert not get_user_model().objects.exists()
