"""Admin configuration for the accounts app."""

from django.contrib import admin

from accounts.forms import AdminLoginForm

from .account_event import AccountEventAdmin
from .invite import InviteAdmin
from .user import UserAdmin

__all__ = ["AccountEventAdmin", "InviteAdmin", "UserAdmin"]

admin.site.login_form = AdminLoginForm
