"""Encrypt secret values before they are stored in the database."""

from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings


class SecretValueError(Exception):
    """A secret cannot be encrypted or decrypted. The message is safe to show."""


def _cipher() -> Fernet:
    """Return the cipher for ``FIELD_ENCRYPTION_KEY``."""
    try:
        return Fernet(settings.FIELD_ENCRYPTION_KEY)
    except ValueError:
        raise SecretValueError(
            "FIELD_ENCRYPTION_KEY is missing or is not a Fernet key. "
            "See docs/runtime-settings.md.",
        ) from None


def encrypt(plaintext: str) -> str:
    """Return ``plaintext`` encrypted, as text."""
    return _cipher().encrypt(plaintext.encode()).decode()


def decrypt(token: str) -> str:
    """Return the text that ``encrypt`` turned into ``token``."""
    try:
        return _cipher().decrypt(token).decode()
    except InvalidToken:
        raise SecretValueError(
            "The saved value was not encrypted with this FIELD_ENCRYPTION_KEY.",
        ) from None
