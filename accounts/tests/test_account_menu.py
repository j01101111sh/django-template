"""Tests for the account links in the header and the menu."""

import pytest
from django.test import Client
from django.urls import reverse

from accounts.tests.factories import UserFactory

pytestmark = pytest.mark.django_db


def test_a_visitor_has_no_account_menu(client: Client) -> None:
    """Visitors see the log in and sign up links instead."""
    page = client.get(reverse("splash")).content.decode()
    assert "account-menu" not in page
    assert "Log In" in page


@pytest.mark.parametrize("is_staff", [False, True])
def test_a_member_has_their_links_in_both_menus(client: Client, is_staff: bool) -> None:
    """Both screen sizes offer the same links, and staff the admin as well."""
    user, _ = UserFactory.create(is_staff=is_staff)
    client.force_login(user)
    page = client.get(reverse("splash")).content.decode()
    links = [
        f'href="{reverse("user_detail", args=[user.username])}"',
        f'href="{reverse("profile_edit")}"',
        f'href="{reverse("password_change")}"',
        f'<form method="post" action="{reverse("logout")}">',
    ]
    assert [page.count(link) for link in links] == [2, 2, 2, 2]
    assert page.count(f'href="{reverse("admin:index")}"') == (2 if is_staff else 0)
    assert "Sign Up" not in page
