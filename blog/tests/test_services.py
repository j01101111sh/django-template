"""Tests for the blog's permission rules."""

from typing import override

from django.contrib.auth.models import AnonymousUser
from django.test import TestCase

from accounts.tests.factories import UserFactory
from blog.models import Post
from blog.services.authors import can_author_posts, eligible_authors
from blog.services.post_access import can_edit_posts, visible_posts


class BlogPermissionTests(TestCase):
    """Staff write and see everything; everyone else sees published posts."""

    @override
    def setUp(self) -> None:
        """Create a staff author, a regular user, a published post and a draft."""
        self.staff, _ = UserFactory.create(is_staff=True)
        self.user, _ = UserFactory.create()
        self.published, self.draft = (
            Post.objects.create(
                title=slug,
                slug=slug,
                content="Content",
                author=self.staff,
                is_published=slug == "published",
            )
            for slug in ("published", "draft")
        )

    def test_drafts_are_for_staff(self) -> None:
        """Only staff see drafts and the edit link."""
        assert set(visible_posts(self.staff)) == {self.published, self.draft}
        assert can_edit_posts(self.staff)
        for user in (self.user, AnonymousUser()):
            with self.subTest(user=str(user)):
                assert set(visible_posts(user)) == {self.published}
                assert not can_edit_posts(user)

    def test_authors_are_staff(self) -> None:
        """The list of eligible authors agrees with the rule for one user."""
        assert can_author_posts(self.staff)
        assert not can_author_posts(self.user)
        assert set(eligible_authors()) == {self.staff}
