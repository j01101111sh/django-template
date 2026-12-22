"""The settings that staff can change in the admin while the app runs.

This module only says what they are, so the settings modules can import it.
``core.services.runtime_settings`` finds their values.
"""

from dataclasses import dataclass
from typing import Literal

from config.env import Env, parse_bool, parse_int

type SettingValue = str | int | bool


@dataclass(frozen=True, slots=True, kw_only=True)
class RuntimeSetting:
    """One runtime setting: its type, default and documentation."""

    key: str
    kind: Literal["str", "int", "bool"]
    default: SettingValue
    description: str
    # For text settings: the only values allowed.
    choices: tuple[str, ...] = ()
    # Encrypted in the database, and never shown in the admin.
    secret: bool = False

    def parse(self, raw: str) -> SettingValue:
        """Return ``raw`` as this setting's type, or raise ``ValueError``."""
        if self.kind == "bool":
            return parse_bool(raw)
        if self.kind == "int":
            return parse_int(raw)
        value = raw.strip()
        if self.choices and value not in self.choices:
            raise ValueError(f"expected one of {', '.join(self.choices)}")
        return value

    def serialize(self, value: SettingValue) -> str:
        """Return ``value`` as the text that ``parse`` reads."""
        return str(value).lower() if isinstance(value, bool) else str(value)


RUNTIME_SETTINGS: dict[str, RuntimeSetting] = {
    setting.key: setting
    for setting in (
        # The product's display name lives here only; no code or module names it.
        RuntimeSetting(
            key="SITE_NAME",
            kind="str",
            default="Django Template",
            description="Display name shown in page titles, the navigation bar and "
            "the footer.",
        ),
        RuntimeSetting(
            key="FEATURE_ANNOUNCEMENTS",
            kind="bool",
            default=True,
            description="Whether announcements are available. When off, their pages "
            "return 404 and their links are hidden. Saved posts are kept.",
        ),
    )
}


def register_runtime_settings(env: Env) -> None:
    """Register each setting's environment variable, and check its value if set."""
    for setting in RUNTIME_SETTINGS.values():
        env.get_parsed(
            setting.key,
            parser=setting.parse,
            type_name=setting.kind,
            default=setting.default,
            description=setting.description,
            secret=setting.secret,
        )
