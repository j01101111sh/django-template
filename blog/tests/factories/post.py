"""Factory for announcements."""

import factory
from factory.django import DjangoModelFactory

from accounts.tests.factories import UserFactory
from blog.models import Post


class PostFactory(DjangoModelFactory[Post]):
    """Builds a published announcement by a member of staff."""

    class Meta:
        """What to build."""

        model = Post

    title = factory.Sequence(lambda n: f"Post {n}")
    slug = factory.Sequence(lambda n: f"post-{n}")
    content = "Text of the announcement."
    author = factory.SubFactory(UserFactory, is_staff=True)
    is_published = True
