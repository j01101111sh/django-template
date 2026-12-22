"""Factory for switched-off kinds."""

import factory
from factory.django import DjangoModelFactory

from accounts.tests.factories import UserFactory
from notifications.models import NotificationKind, NotificationOptOut


class NotificationOptOutFactory(DjangoModelFactory[NotificationOptOut]):
    """Builds one person's choice to get no notices about passwords."""

    class Meta:
        """What to build."""

        model = NotificationOptOut

    user = factory.SubFactory(UserFactory)
    kind = NotificationKind.PASSWORD_CHANGED
