"""Typed access to environment variables.

Every setting that comes from the environment is read through an ``Env`` instance.
Each read registers the variable once, with its type, default and description, so
the registry doubles as the source for the generated configuration reference.
"""

import os
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

from django.core.exceptions import ImproperlyConfigured

_TRUE_VALUES = frozenset({"1", "true", "yes", "on"})
_FALSE_VALUES = frozenset({"0", "false", "no", "off"})


@dataclass(frozen=True, slots=True, kw_only=True)
class EnvVar:
    """One registered environment variable and how it is documented."""

    name: str
    type_name: str
    default: object
    description: str
    required_in_prod: bool = False
    # Needed in development and tests too, not only in production.
    required_everywhere: bool = False
    # How to fix it, added to the error when the variable is missing.
    hint: str = ""
    # Setting this other variable instead also satisfies the requirement.
    alternative: str | None = None
    secret: bool = False


def parse_bool(raw: str) -> bool:
    """Parse a boolean such as ``true``, ``0``, ``yes`` or ``off``."""
    value = raw.strip().lower()
    if value in _TRUE_VALUES:
        return True
    if value in _FALSE_VALUES:
        return False
    allowed = ", ".join(sorted(_TRUE_VALUES | _FALSE_VALUES))
    raise ValueError(f"expected one of {allowed}")


def parse_int(raw: str) -> int:
    """Parse a base-10 integer."""
    try:
        return int(raw.strip(), 10)
    except ValueError:
        raise ValueError("expected an integer") from None


def parse_list(raw: str) -> list[str]:
    """Split a comma-separated value into stripped, non-empty items."""
    return [item.strip() for item in raw.split(",") if item.strip()]


class Env:
    """Reads typed values from an environment mapping and records each variable."""

    def __init__(self, environ: Mapping[str, str] | None = None) -> None:
        """Create a reader over ``environ``, which defaults to ``os.environ``."""
        self._environ = os.environ if environ is None else environ
        self._registry: dict[str, EnvVar] = {}

    @property
    def variables(self) -> tuple[EnvVar, ...]:
        """Every registered variable, in registration order."""
        return tuple(self._registry.values())

    def get_str(
        self,
        name: str,
        *,
        default: str,
        description: str,
        required_in_prod: bool = False,
        required_everywhere: bool = False,
        hint: str = "",
        alternative: str | None = None,
        secret: bool = False,
    ) -> str:
        """Read and register a string variable."""
        var = EnvVar(
            name=name,
            type_name="str",
            default=default,
            description=description,
            required_in_prod=required_in_prod,
            required_everywhere=required_everywhere,
            hint=hint,
            alternative=alternative,
            secret=secret,
        )
        return self._read(var, str.strip, default)

    def get_bool(
        self,
        name: str,
        *,
        default: bool,
        description: str,
        required_in_prod: bool = False,
    ) -> bool:
        """Read and register a boolean variable."""
        var = EnvVar(
            name=name,
            type_name="bool",
            default=default,
            description=description,
            required_in_prod=required_in_prod,
        )
        return self._read(var, parse_bool, default)

    def get_int(
        self,
        name: str,
        *,
        default: int,
        description: str,
        required_in_prod: bool = False,
    ) -> int:
        """Read and register an integer variable."""
        var = EnvVar(
            name=name,
            type_name="int",
            default=default,
            description=description,
            required_in_prod=required_in_prod,
        )
        return self._read(var, parse_int, default)

    def get_list(
        self,
        name: str,
        *,
        default: Sequence[str],
        description: str,
        required_in_prod: bool = False,
    ) -> list[str]:
        """Read and register a comma-separated list variable."""
        var = EnvVar(
            name=name,
            type_name="list",
            default=list(default),
            description=description,
            required_in_prod=required_in_prod,
        )
        return self._read(var, parse_list, list(default))

    def get_parsed[T](
        self,
        name: str,
        *,
        parser: Callable[[str], T],
        type_name: str,
        default: T,
        description: str,
        required_in_prod: bool = False,
        secret: bool = False,
    ) -> T:
        """Read and register a variable that has a parser of its own.

        ``parser`` raises ``ValueError`` for text it does not accept.
        """
        var = EnvVar(
            name=name,
            type_name=type_name,
            default=default,
            description=description,
            required_in_prod=required_in_prod,
            secret=secret,
        )
        return self._read(var, parser, default)

    def secret_values(self) -> list[str]:
        """Return the value of every secret variable that is set, for redaction."""
        values = (self.raw(var.name) for var in self._registry.values() if var.secret)
        return [value.strip() for value in values if value is not None]

    def missing_required(self, *, production: bool) -> list[EnvVar]:
        """Return the required variables that are unset or empty.

        Outside ``production`` only those marked ``required_everywhere`` count.
        """
        return [
            var
            for var in self._registry.values()
            if (var.required_everywhere or (production and var.required_in_prod))
            and self.raw(var.name) is None
            and (var.alternative is None or self.raw(var.alternative) is None)
        ]

    def check_required(self, *, production: bool) -> None:
        """Raise ``ImproperlyConfigured`` naming every missing required variable."""
        missing = self.missing_required(production=production)
        if missing:
            names = ", ".join(var.name for var in missing)
            hints = [var.hint for var in missing if var.hint]
            raise ImproperlyConfigured(
                " ".join([f"Missing required environment variables: {names}.", *hints]),
            )

    def raw(self, name: str) -> str | None:
        """Return the raw value of ``name``, treating a blank value as unset."""
        value = self._environ.get(name)
        if value is None or not value.strip():
            return None
        return value

    def _read[T](self, var: EnvVar, parser: Callable[[str], T], default: T) -> T:
        """Register ``var`` and return its parsed value, or ``default`` if unset."""
        if var.name in self._registry:
            raise ValueError(f"Environment variable {var.name} is registered twice")
        self._registry[var.name] = var
        raw = self.raw(var.name)
        if raw is None:
            return default
        try:
            return parser(raw)
        except ValueError as exc:
            got = "" if var.secret else f" (got {raw!r})"
            raise ImproperlyConfigured(
                f"Environment variable {var.name} is invalid: {exc}{got}",
            ) from None


# The process-wide reader that every settings module uses.
env = Env()
