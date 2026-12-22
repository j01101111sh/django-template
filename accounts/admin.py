from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from accounts.forms import UserCreateForm, UserProfileForm
from accounts.models import User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    """Django's user admin plus the profile fields."""

    add_form = UserCreateForm
    form = UserProfileForm
    model = User
    list_display = [
        "email",
        "username",
        "location",
        "is_staff",
        "is_test_user",
    ]

    fieldsets = list(DjangoUserAdmin.fieldsets or []) + [
        (None, {"fields": ("bio", "location", "website", "is_test_user")}),
    ]
    add_fieldsets = list(DjangoUserAdmin.add_fieldsets or []) + [
        (None, {"fields": ("bio", "location", "website", "is_test_user")}),
    ]
