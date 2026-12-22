"""Read-only admin for the audit log."""

from typing import override

from django.contrib import admin
from django.http import HttpRequest

from accounts.models import AccountEvent
from accounts.services.audit_log import account_name


@admin.register(AccountEvent)
class AccountEventAdmin(admin.ModelAdmin):  # ty: ignore[missing-type-argument]  # not subscriptable at runtime
    """Shows the events. Nobody can add, change or delete one here."""

    list_display = ("occurred_at", "kind", "account", "by", "ip_address")
    list_filter = ("kind", "occurred_at")
    list_select_related = ("user", "actor")
    search_fields = ("user__username", "ip_address")
    fields = ("occurred_at", "kind", "account", "by", "ip_address")

    @admin.display(description="account", ordering="user_id")
    def account(self, event: AccountEvent) -> str:
        """Return whose account it is."""
        return account_name(event, "user")

    @admin.display(description="by", ordering="actor_id")
    def by(self, event: AccountEvent) -> str:
        """Return who did it, if it was someone else."""
        return account_name(event, "actor")

    @override
    def has_add_permission(self, request: HttpRequest) -> bool:
        """Only the app writes events."""
        return False

    @override
    def has_change_permission(
        self,
        request: HttpRequest,
        obj: AccountEvent | None = None,
    ) -> bool:
        """Events are never changed."""
        return False

    @override
    def has_delete_permission(
        self,
        request: HttpRequest,
        obj: AccountEvent | None = None,
    ) -> bool:
        """Deleting old events is left to the shell. See docs/accounts.md."""
        return False
