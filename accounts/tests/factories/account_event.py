"""Factory for account events."""

import factory
from factory.django import DjangoModelFactory

from accounts.models import AccountEvent, AccountEventKind

from .user import UserFactory


class AccountEventFactory(DjangoModelFactory[AccountEvent]):
    """Builds a sign-in. The new user's own "created" event comes before it."""

    class Meta:
        """What to build."""

        model = AccountEvent

    kind = AccountEventKind.SIGNED_IN
    user = factory.SubFactory(UserFactory)
    ip_address = "192.0.2.1"
