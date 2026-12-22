"""Views for the accounts app."""

from .account_delete import AccountDeleteView
from .login import LoginView
from .logout import LogoutView
from .password_change import PasswordChangeView
from .password_reset import PasswordResetDoneView, PasswordResetView
from .password_reset_confirm import PasswordResetConfirmView
from .profile_detail import UserDetailView
from .profile_edit import UserUpdateView
from .signup import SignUpView

__all__ = [
    "AccountDeleteView",
    "LoginView",
    "LogoutView",
    "PasswordChangeView",
    "PasswordResetConfirmView",
    "PasswordResetDoneView",
    "PasswordResetView",
    "SignUpView",
    "UserDetailView",
    "UserUpdateView",
]
