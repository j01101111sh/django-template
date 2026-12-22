# Browser tests

The tests in `e2e/` use the site the way a visitor does: in Chromium, against the
production [image](docker.md) with PostgreSQL and Redis. `uv run pytest` leaves them out.

| File | What it does |
| --- | --- |
| `test_accounts.py` | invites a visitor in the admin, signs up with the link, signs in and out, and gets both forms wrong |
| `test_notifications.py` | changes a password, reads the notification about it and switches that kind off |
| `test_blog.py` | publishes an announcement and a draft in the admin, then reads the site as a visitor |
| `test_admin.py` | opens each kind of admin page and the operations dashboard, and checks that visitors have to sign in |
| `test_checks.py` | makes each problem listed below happen, and checks that it is noticed |

## What fails a test

Every test runs twice: in a window 1280 px wide, and on a 360 px wide touch screen. It
fails when a page

- logs a console error, which includes any script error, missing file or
  [content security policy](csp.md) violation
- has an accessibility problem that [axe](https://github.com/dequelabs/axe-core) can
  detect, of any severity
- is wider than the window, so that it scrolls sideways.

axe finds only some accessibility problems. It cannot tell, for example, whether a page
makes sense with a screen reader.

Django's own admin pages have two problems that this project cannot fix. They are in
`KNOWN_VIOLATIONS` in `e2e/support/checks.py`, each allowed on one path only. Fix a
problem in the project's own pages instead of adding it there.

## Run them

This needs Docker. Install the browser once, and again after Playwright is updated:

```sh
uv run playwright install --with-deps chromium
```

Then build the image and test it:

```sh
docker build --tag app:e2e .
scripts/e2e.sh app:e2e
```

The script starts `compose.yaml` and `compose.image.yaml` on a free port, creates an
administrator with a random password, runs the tests, and deletes the stack with its
data. A stack that is already running is not touched. Build the image again after every
change to the site; a change to the tests alone does not need it.

Arguments after the image go to pytest:

| Command | Use |
| --- | --- |
| `scripts/e2e.sh app:e2e -k phone` | one window size: `phone` or `desktop` |
| `scripts/e2e.sh app:e2e -k "blog and desktop"` | one file in one window size |
| `scripts/e2e.sh app:e2e --headed --slowmo 500` | watch the browser |
| `scripts/e2e.sh app:e2e --tracing retain-on-failure` | record failed tests; open the file with `uv run playwright show-trace` |

Set `E2E_CHROMIUM_PATH` to use a Chromium that is already installed.

## When one fails

`e2e-results/` has a screenshot of each failed test and the log of each service. In CI,
download it from the run's summary page, where it is the `e2e-results` artifact. It is
kept for 7 days.

## Add a test

```python
def test_contact_page(page: Page) -> None:
    """A visitor can read the contact page."""
    visit(page, "/contact/")
    page.get_by_role("link", name="Email us").click()
    check_page(page)
```

`visit` opens a page and checks it. After a click or a submitted form, call `check_page`
yourself. Console errors are always checked. Each test starts signed out, in a new browser
profile, but all tests share one database, so give anything a test creates a unique name.
