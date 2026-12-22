"""Make the random tokens in invite and setup links, and the hashes that are saved."""

import hashlib
import secrets


def new_token() -> str:
    """Return a token that nobody can guess, for use in a URL."""
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """Return what is saved for ``token``.

    A fast hash is enough: unlike a password, the token is too random to guess.
    """
    return hashlib.sha256(token.encode()).hexdigest()
