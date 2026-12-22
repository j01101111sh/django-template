"""Who can create an account: the ``REGISTRATION_MODE`` runtime setting."""

from config.runtime_settings import RegistrationMode
from core.services import runtime_settings


def registration_mode() -> RegistrationMode:
    """Return the mode that applies now."""
    return RegistrationMode(runtime_settings.get_str("REGISTRATION_MODE"))


def signup_allowed() -> bool:
    """Return whether anyone can sign up."""
    return registration_mode() is RegistrationMode.OPEN


def invites_allowed() -> bool:
    """Return whether invite links work."""
    return registration_mode() is not RegistrationMode.DISABLED
