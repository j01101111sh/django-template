"""Admin configuration for users."""

from typing import override

from django.conf import settings
from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import QuerySet
from django.http import HttpRequest, HttpResponse, HttpResponseRedirect

from accounts.models import AccountEventKind, User
from accounts.services.account_notices import tell_password_changed
from accounts.services.audit_log import record_event
from accounts.services.reset_links import create_link_as_staff


@admin.action(description="Create a password reset link", permissions=["change"])
def create_reset_link(
    modeladmin: admin.ModelAdmin[User],
    request: HttpRequest,
    queryset: QuerySet[User],
) -> None:
    """Show a one-time link for the selected user, to pass on to them."""
    users = list(queryset[:2])
    if len(users) != 1:
        modeladmin.message_user(request, "Select one user.", messages.ERROR)
        return
    (user,) = users
    actor = request.user
    if not isinstance(actor, User):
        raise PermissionDenied
    try:
        url = create_link_as_staff(actor, user, request)
    except PermissionDenied as error:
        modeladmin.message_user(request, str(error), messages.ERROR)
        return
    hours = settings.PASSWORD_RESET_TIMEOUT // 3600
    modeladmin.message_user(
        request,
        f"Give this link to {user} only. It works once, for {hours} hours: {url}",
        messages.SUCCESS,
    )


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    """Admin for users, with the profile fields added."""

    list_display = (
        "email",
        "username",
        "location",
        "is_staff",
        "is_test_user",
    )
    actions = (create_reset_link,)  # ty: ignore[invalid-assignment]  # the stubs want a list of unbound methods

    fieldsets = (
        *(DjangoUserAdmin.fieldsets or ()),
        (None, {"fields": ("bio", "location", "website", "is_test_user")}),
    )
    add_fieldsets = (
        *(DjangoUserAdmin.add_fieldsets or ()),
        (None, {"fields": ("email", "bio", "location", "website", "is_test_user")}),
    )

    @override
    def delete_model(self, request: HttpRequest, obj: User) -> None:
        """Record that a member of staff deleted the account."""
        user_id = obj.pk
        super().delete_model(request, obj)
        self._record_deletion(request, user_id)

    @override
    def delete_queryset(self, request: HttpRequest, queryset: QuerySet[User]) -> None:
        """Record each account that a member of staff deleted from the list."""
        user_ids = list(queryset.order_by("pk").values_list("pk", flat=True))
        super().delete_queryset(request, queryset)
        for user_id in user_ids:
            self._record_deletion(request, user_id)

    def _record_deletion(self, request: HttpRequest, user_id: int) -> None:
        """Record one deleted account."""
        record_event(
            AccountEventKind.DELETED,
            user_id=user_id,
            actor=request.user,
            request=request,
        )

    @override
    @transaction.atomic
    def user_change_password(
        self,
        request: HttpRequest,
        id: str,
        form_url: str = "",
    ) -> HttpResponse:
        """Record that a member of staff changed the password, and tell the user."""
        response = super().user_change_password(request, id, form_url)
        # Django redirects after a change, and shows the form again after an error.
        if request.method == "POST" and isinstance(response, HttpResponseRedirect):
            record_event(
                AccountEventKind.PASSWORD_CHANGED,
                user_id=int(id),
                actor=request.user,
                request=request,
            )
            tell_password_changed(User.objects.get(pk=id))
        return response
