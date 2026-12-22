"""Admin for invite links: create, list and revoke them."""

from typing import override

from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.db.models import QuerySet
from django.forms import ModelForm
from django.http import HttpRequest

from accounts.forms import InviteForm
from accounts.models import Invite, User
from accounts.services.invites import (
    can_revoke_invites,
    invite_status,
    issue_invite,
    revoke_invites,
)
from accounts.services.registration import invites_allowed


def _staff(request: HttpRequest) -> User:
    """Return the signed-in user, as the type that the services take."""
    if not isinstance(request.user, User):
        raise PermissionDenied
    return request.user


@admin.action(description="Revoke selected invites", permissions=["revoke"])
def revoke(
    modeladmin: admin.ModelAdmin[Invite],
    request: HttpRequest,
    queryset: QuerySet[Invite],
) -> None:
    """Stop the selected links from working."""
    count = revoke_invites(queryset, actor=_staff(request), request=request)
    modeladmin.message_user(request, f"Invites revoked: {count}.", messages.SUCCESS)


@admin.register(Invite)
class InviteAdmin(admin.ModelAdmin):  # ty: ignore[missing-type-argument]  # not subscriptable at runtime
    """Shows a new invite's link once. After that, it can only be revoked."""

    form = InviteForm
    list_display = (
        "__str__",
        "status",
        "use_count",
        "max_uses",
        "expires_at",
        "created_by",
    )
    list_select_related = ("created_by",)
    search_fields = ("note",)
    actions = (revoke,)  # ty: ignore[invalid-assignment]  # the stubs want a list of unbound methods

    @admin.display(description="status")
    def status(self, invite: Invite) -> str:
        """Return whether the link works."""
        return invite_status(invite).value

    @override
    def get_fields(
        self,
        request: HttpRequest,
        obj: Invite | None = None,
    ) -> tuple[str, ...]:
        """Ask for the choices of a new invite, or show everything about an old one."""
        if obj is None:
            return ("note", "max_uses", "lifetime")
        return (
            "note",
            "status",
            "use_count",
            "max_uses",
            "created_at",
            "created_by",
            "expires_at",
            "revoked_at",
        )

    @override
    def save_model(
        self,
        request: HttpRequest,
        obj: Invite,
        form: ModelForm[Invite],
        change: bool,
    ) -> None:
        """Create the invite and show its link."""
        url = issue_invite(
            obj,
            actor=_staff(request),
            lifetime=form.cleaned_data["lifetime"],
            request=request,
        )
        self.message_user(
            request,
            f"Copy this link now, because it is not shown again: {url}",
            messages.SUCCESS,
        )
        if not invites_allowed():
            self.message_user(
                request,
                "Registration is disabled, so the link does not work until you change "
                "REGISTRATION_MODE under Runtime settings.",
                messages.WARNING,
            )

    @override
    def has_change_permission(
        self,
        request: HttpRequest,
        obj: Invite | None = None,
    ) -> bool:
        """Nobody edits an invite: they revoke it and create another."""
        return False

    @override
    def has_view_permission(
        self,
        request: HttpRequest,
        obj: Invite | None = None,
    ) -> bool:
        """Let people who may revoke invites see them too."""
        return super().has_view_permission(
            request,
            obj,
        ) or self.has_revoke_permission(request)

    def has_revoke_permission(self, request: HttpRequest) -> bool:
        """Return whether to offer the action."""
        return isinstance(request.user, User) and can_revoke_invites(request.user)
