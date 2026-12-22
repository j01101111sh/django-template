"""Factory for users."""

import secrets

import factory
from factory.django import DjangoModelFactory, Password

from accounts.models import User

# Every user from the factory has this password, so that tests can log in.
DEFAULT_PASSWORD = secrets.token_urlsafe(16)


class UserFactory(DjangoModelFactory[User]):
    """Builds an active user without any rights."""

    class Meta:
        """What to build."""

        model = User

    username = factory.Sequence(lambda n: f"user{n}")
    email = factory.LazyAttribute(lambda user: f"{user.username}@example.com")
    password = Password(DEFAULT_PASSWORD)
