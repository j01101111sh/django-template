"""Writing announcements in the admin and reading them on the site."""

import secrets

from playwright.sync_api import Page, expect

from e2e.conftest import Account
from e2e.support.checks import check_page
from e2e.support.pages import sign_in_to_admin, visit

CONTENT = """\
Some **bold** text and a [link](https://example.com).

| Day | Hours |
| --- | --- |
| Monday | 9 to 5 |
"""


def write_post(page: Page, author: Account, title: str, *, published: bool) -> None:
    """Add an announcement through the admin's form."""
    visit(page, "/admin/blog/post/add/")
    page.get_by_label("Title").press_sequentially(title)
    expect(page.get_by_label("Slug")).to_have_value(title.lower().replace(" ", "-"))
    page.get_by_label("Content").fill(CONTENT)
    page.get_by_label("Author").select_option(label=author.username)
    page.get_by_label("Is published").set_checked(published)
    page.get_by_role("button", name="Save", exact=True).click()
    expect(page.get_by_text("was added successfully")).to_be_visible()
    check_page(page)


def test_visitors_read_what_staff_publish(page: Page, admin: Account) -> None:
    """A published announcement is on the site; a draft is for staff only."""
    mark = secrets.token_hex(4)
    published, draft = f"Opening hours {mark}", f"Secret plans {mark}"
    sign_in_to_admin(page, admin.username, admin.password)
    write_post(page, admin, published, published=True)
    write_post(page, admin, draft, published=False)
    visit(page, "/blog/")
    expect(page.get_by_role("heading", name=draft)).to_be_visible()

    page.context.clear_cookies()
    visit(page, "/blog/")
    expect(page.get_by_role("heading", name=draft)).to_have_count(0)
    page.get_by_role("link", name=f"Read more: {published}").click()
    expect(page.get_by_role("heading", level=1, name=published)).to_be_visible()
    expect(page.get_by_role("cell", name="9 to 5")).to_be_visible()
    check_page(page)
