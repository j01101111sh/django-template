"""Mask secrets in text before it is logged or reported.

Two rules work together:

* **Known values.** The value of every secret environment variable, and any value
  passed to ``register_secret``, is masked wherever it appears.
* **Patterns.** Secrets that cannot be known in advance are masked by where they
  appear: after names like ``token=`` or ``"password":``, in ``Authorization``
  headers, in URL passwords, and in password reset, invite and setup links.
"""

import re
from collections.abc import Iterable

REDACTED = "[REDACTED]"

# Masking a shorter value would also hide ordinary words and numbers.
MIN_SECRET_LENGTH = 8

# The word parts are bounded so that a long run of text stays quick to search.
_SENSITIVE_NAME = (
    r"[\w-]{0,40}(?:token|secret|password|passwd|passphrase|sessionid"
    r"|(?:api|access|private|encryption)[_-]?key)[\w-]{0,40}"
)
# A quoted value, or everything up to a space, quote or separator.
_VALUE = r"""(?:"[^"]*"|'[^']*'|[^\s"'&,;<>()\[\]{}]+)"""

_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    # Authorization: Bearer <key>
    (
        re.compile(
            rf"""(authorization["']?\s*[:=]\s*)(?:"[^"]*"|'[^']*'|(?:\w+\s+)?{_VALUE})""",
            re.IGNORECASE,
        ),
        rf"\1{REDACTED}",
    ),
    (re.compile(r"\b(Bearer\s+)[\w.~+/=-]+", re.IGNORECASE), rf"\1{REDACTED}"),
    # postgres://user:<password>@host
    (re.compile(r"(://[^:/@\s]*:)[^@/\s]+@"), rf"\1{REDACTED}@"),
    # Django's password reset links: /reset/<user>/<token>/
    (re.compile(r"(/reset/[^/\s]+/)[^/?#\s\"'<>]+"), rf"\1{REDACTED}"),
    # Invite and first-admin links: /invite/<token>/ and /setup/<token>/.
    # This also masks the invite numbers in the admin's addresses.
    (re.compile(r"(/(?:invite|setup)/)[^/?#\s\"'<>]+"), rf"\1{REDACTED}"),
    # name=value, name: value and "name": "value"
    (
        re.compile(rf"""({_SENSITIVE_NAME}["']?\s*[:=]\s*){_VALUE}""", re.IGNORECASE),
        rf"\1{REDACTED}",
    ),
)
_SENSITIVE_NAME_RE = re.compile(_SENSITIVE_NAME, re.IGNORECASE)

_known_secrets: frozenset[str] = frozenset()


def register_secrets(values: Iterable[str]) -> None:
    """Mask each of ``values`` from now on, except those too short to mask safely."""
    global _known_secrets
    # Replaced rather than changed, so another thread can be reading the old set.
    _known_secrets |= {value for value in values if len(value) >= MIN_SECRET_LENGTH}


def register_secret(value: str) -> None:
    """Mask ``value`` from now on. Use it for secrets loaded while running."""
    register_secrets([value])


def is_secret_name(name: str) -> bool:
    """Return whether ``name`` names a secret, such as ``reset_token``."""
    return _SENSITIVE_NAME_RE.fullmatch(name) is not None


def redact(text: str) -> str:
    """Return ``text`` with every known or secret-shaped value masked."""
    # Longest first, so a secret that contains another is masked whole.
    for value in sorted(_known_secrets, key=len, reverse=True):
        text = text.replace(value, REDACTED)
    for pattern, replacement in _PATTERNS:
        text = pattern.sub(replacement, text)
    return text
