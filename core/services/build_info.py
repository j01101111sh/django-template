"""Which version and commit of the code is running."""

from dataclasses import dataclass

from django.conf import settings

SHORT_COMMIT_LENGTH = 7


@dataclass(frozen=True, slots=True)
class BuildInfo:
    """The version and commit that the running image was built from."""

    version: str
    commit: str

    @property
    def label(self) -> str:
        """Return one line for people, such as ``1.2.3 (0ff8ff8)``."""
        if self.commit:
            return f"{self.version} ({self.commit[:SHORT_COMMIT_LENGTH]})"
        return self.version


def get_build_info() -> BuildInfo:
    """Read the running version and commit from the settings."""
    return BuildInfo(version=settings.APP_VERSION, commit=settings.APP_COMMIT)
