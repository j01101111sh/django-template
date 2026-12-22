"""Factory for saved runtime settings."""

import factory
from factory.django import DjangoModelFactory

from core.models import SiteSetting


class SiteSettingFactory(DjangoModelFactory[SiteSetting]):
    """Builds a row that no runtime setting uses, unless the test gives a ``key``."""

    class Meta:
        """What to build."""

        model = SiteSetting

    key = factory.Sequence(lambda n: f"SETTING_{n}")
    value = "value"
