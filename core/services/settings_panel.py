"""The operations panel that shows features and where runtime settings come from."""

from config.runtime_settings import RUNTIME_SETTINGS
from core.services.features import FEATURES
from core.services.ops_dashboard import OpsPanel
from core.services.runtime_settings import resolve_many
from core.services.tables import Column, build_table


def build_settings_panel() -> dict[str, object]:
    """Return which features are on, and the source of each setting.

    Values are left out, so a secret one cannot be shown by mistake.
    """
    settings = resolve_many(RUNTIME_SETTINGS)
    return {
        "features_table": build_table(
            caption="Features",
            columns=(Column(label="Feature"), Column(label="State")),
            rows=[
                (
                    feature.name.replace("_", " ").capitalize(),
                    "On" if settings[feature.setting_key].value else "Off",
                )
                for feature in FEATURES
            ],
            empty_title="No features",
            empty_message="Features that staff can switch off appear here.",
        ),
        "sources_table": build_table(
            caption="Runtime settings",
            columns=(Column(label="Setting"), Column(label="Comes from")),
            rows=[
                (key, resolved.source.value.capitalize())
                for key, resolved in settings.items()
            ],
        ),
    }


SETTINGS_PANEL = OpsPanel(
    slug="settings",
    title="Features and settings",
    template_name="core/ops/settings.html",
    build=build_settings_panel,
)
