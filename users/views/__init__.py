"""Views for the users app."""

from .profiles import UserDetailView, UserUpdateView
from .signup import SignUpView

__all__ = ["SignUpView", "UserDetailView", "UserUpdateView"]
