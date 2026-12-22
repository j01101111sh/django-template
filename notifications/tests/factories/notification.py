"""Factory for notifications."""

import factory
from factory.django import DjangoModelFactory

from accounts.tests.factories import UserFactory
from notifications.models import Notification, NotificationKind


class NotificationFactory(DjangoModelFactory[Notification]):
    """Builds an unread notification without a link."""

    class Meta:
        """What to build."""

        model = Notification

    recipient = factory.SubFactory(UserFactory)
    kind = NotificationKind.PASSWORD_CHANGED
    title = factory.Sequence(lambda number: f"Something happened ({number})")
