"""What every page is checked for: browser errors, accessibility and layout."""

from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlsplit

from axe_playwright_python.sync_playwright import Axe
from playwright.sync_api import BrowserContext, ConsoleMessage, Page, WebError

# Problems in pages this project does not write: the axe rule, and the start of the
# paths where it is allowed. Give each entry a reason.
KNOWN_VIOLATIONS: dict[str, str] = {
    # Django's admin puts the site name in a <div> on its sign-in page.
    "page-has-heading-one": "/admin/login/",
    # Django's admin labels the search icons of its two-list group picker.
    "aria-prohibited-attr": "/admin/accounts/user/",
}


@dataclass
class BrowserErrors:
    """Collects what goes wrong in the browser while a test runs.

    Chromium reports a content security policy violation, a missing file and a failed
    request as console errors, so listening to the console covers them all.
    """

    problems: list[str] = field(default_factory=list)

    def watch(self, context: BrowserContext) -> None:
        """Listen to every page of ``context``, including ones opened later."""
        context.on("console", self._on_console)
        context.on("weberror", self._on_web_error)

    def _on_console(self, message: ConsoleMessage) -> None:
        """Keep a message that the browser shows as an error."""
        if message.type == "error":
            source = message.location["url"]
            self._add(message.page, f"{message.text} ({source})")

    def _on_web_error(self, error: WebError) -> None:
        """Keep an exception that no script caught."""
        self._add(error.page, str(error.error))

    def _add(self, page: Page | None, text: str) -> None:
        """Keep ``text`` with the address of the page it happened on."""
        self.problems.append(f"{page.url if page else 'unknown page'}: {text}")


def accessibility_problems(page: Page) -> list[str]:
    """Return one line for each problem that axe finds on ``page``."""
    path = urlsplit(page.url).path
    violations: list[dict[str, Any]] = Axe().run(page).response["violations"]
    return [
        f"{violation['impact']} {violation['id']}: {violation['help']} "
        f"({'; '.join(str(node['target']) for node in violation['nodes'][:5])})"
        for violation in violations
        if not path.startswith(KNOWN_VIOLATIONS.get(violation["id"], "\0"))
    ]


def sideways_overflow(page: Page) -> int:
    """Return how many pixels ``page`` is wider than the window."""
    return int(
        page.evaluate(
            "document.documentElement.scrollWidth"
            " - document.documentElement.clientWidth",
        ),
    )


def check_page(page: Page) -> None:
    """Fail if the open page has an accessibility problem or scrolls sideways.

    Call it on every page a test reaches. Browser errors need no call: the
    ``browser_errors`` fixture fails the test at its end.
    """
    problems = accessibility_problems(page)
    assert not problems, f"axe on {page.url}:\n" + "\n".join(problems)
    overflow = sideways_overflow(page)
    assert overflow <= 0, f"{page.url} is {overflow}px wider than the window"
