"""Tests for who may edit a profile."""

from django.contrib.auth.models import AnonymousUser
from django.test import TestCase

from accounts.services.profile_access import can_edit_profile
from accounts.tests.factories import UserFactory


class ProfileAccessTests(TestCase):
    """People edit their own profile and nobody else's."""

    def test_only_the_owner_may_edit(self) -> None:
        """Other users, staff and anonymous visitors are refused."""
        owner, _ = UserFactory.create()
        other, _ = UserFactory.create()
        staff, _ = UserFactory.create(is_staff=True)
        self.assertTrue(can_edit_profile(owner, owner))
        for user in (other, staff, AnonymousUser()):
            with self.subTest(user=str(user)):
                self.assertFalse(can_edit_profile(user, owner))
