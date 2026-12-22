"""Admin configuration for the accounts app."""

from django.contrib import admin

from accounts.forms import AdminLoginForm

from .account_event import AccountEventAdmin
from .user import UserAdmin

__all__ = ["AccountEventAdmin", "UserAdmin"]

admin.site.login_form = AdminLoginForm
