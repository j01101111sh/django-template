"""Views for the accounts app."""

from .profile_detail import UserDetailView
from .profile_edit import UserUpdateView
from .signup import SignUpView

__all__ = ["SignUpView", "UserDetailView", "UserUpdateView"]
