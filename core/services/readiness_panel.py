"""The operations panel that shows the readiness checks."""

from core.services.ops_dashboard import OpsPanel
from core.services.readiness import run_readiness_checks


def build_readiness_panel() -> dict[str, object]:
    """Run the same checks as ``/readyz``."""
    return {"checks": run_readiness_checks()}


READINESS_PANEL = OpsPanel(
    slug="readiness",
    title="Readiness",
    template_name="core/ops/readiness.html",
    build=build_readiness_panel,
    refresh_seconds=30,
)
