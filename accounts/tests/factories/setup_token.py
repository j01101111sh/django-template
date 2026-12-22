"""Factory for setup tokens."""

from datetime import timedelta

import factory
from django.utils import timezone
from factory.django import DjangoModelFactory

from accounts.models import SetupToken
from accounts.services.link_tokens import hash_token, new_token


class SetupTokenFactory(DjangoModelFactory[SetupToken]):
    """Builds the row of a setup link. Its token is not kept."""

    class Meta:
        """What to build."""

        model = SetupToken

    token_hash = factory.LazyFunction(lambda: hash_token(new_token()))
    expires_at = factory.LazyFunction(lambda: timezone.now() + timedelta(hours=1))
