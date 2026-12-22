"""Signal receivers for the accounts app."""

from .log_user_creation import log_user_creation

__all__ = ["log_user_creation"]
