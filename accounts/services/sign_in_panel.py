"""The operations panel that shows failed sign-ins and lockouts."""

from datetime import timedelta

from django.db.models import Count, Q
from django.utils import timezone

from accounts.models import AccountEvent, AccountEventKind
from accounts.services.audit_log import account_name
from core.services.ops_dashboard import OpsPanel
from core.services.tables import Column, build_table

PERIOD = timedelta(hours=24)
EVENT_LIMIT = 10


def build_sign_in_panel() -> dict[str, object]:
    """Count the failures and lockouts in the last 24 hours, and list the newest."""
    events = AccountEvent.objects.filter(
        kind__in=[AccountEventKind.SIGN_IN_FAILED, AccountEventKind.LOCKED_OUT],
        occurred_at__gte=timezone.now() - PERIOD,
    )
    counts = events.aggregate(
        failed=Count("pk", filter=Q(kind=AccountEventKind.SIGN_IN_FAILED)),
        lockouts=Count("pk", filter=Q(kind=AccountEventKind.LOCKED_OUT)),
    )
    return {
        **counts,
        "events_table": build_table(
            caption="Newest failed sign-ins and lockouts",
            columns=(
                Column(label="Time (UTC)"),
                Column(label="Event"),
                Column(label="Account"),
                Column(label="IP address"),
            ),
            rows=[
                (
                    event.occurred_at.strftime("%Y-%m-%d %H:%M"),
                    event.get_kind_display(),
                    # The log has no account when the typed username does not exist.
                    "No such account"
                    if event.user_id is None
                    else account_name(event, "user"),
                    event.ip_address or "Unknown",
                )
                for event in events.select_related("user")[:EVENT_LIMIT]
            ],
            empty_title="No failed sign-ins",
            empty_message="There were none in the last 24 hours.",
        ),
    }


SIGN_IN_PANEL = OpsPanel(
    slug="sign-ins",
    title="Failed sign-ins",
    template_name="accounts/ops/sign_ins.html",
    build=build_sign_in_panel,
    permission="accounts.view_accountevent",
)
