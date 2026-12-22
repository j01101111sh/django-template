# Operations dashboard

Staff see at `/ops/` whether the site is healthy. The link, **Operations**, is in the
account menu. Visitors are sent to log in, and other users get a 403.

| Panel | Shows | Who sees it | Refreshes every |
| --- | --- | --- | --- |
| Readiness | the database, cache and migration checks of [`/readyz`](health.md) | all staff | 30 seconds |
| Features and settings | which [features](runtime-settings.md#feature-switches) are on, and whether each runtime setting comes from the environment, the database or its default | all staff | 60 seconds |
| Failed sign-ins | how many sign-ins failed and lockouts began in the last 24 hours, and the newest 10 | staff with the **Can view account event** permission | 60 seconds |

Times are in UTC. The settings panel never shows values, secret or not. Staff who may see
them find them in the admin.

Everything is read when the page asks for it, so the page needs no worker or scheduler.
Without JavaScript, reload the page to refresh it.

If the database is down, staff cannot be recognised and the page does not open. Use
`/readyz` then. An open page moves to the error page at its next refresh.

## When a panel fails

The panel says that it could not be loaded, and the others still work. The cause is in
the log, as an error from `core.services.ops_dashboard`.

## Add a panel

1. Write a function that returns the panel's data, and describe the panel, in your app's
   `services/`:

   ```python
   from core.services.ops_dashboard import OpsPanel


   def build_drafts_panel() -> dict[str, object]:
       """Count the drafts."""
       return {"drafts": Post.objects.filter(is_published=False).count()}


   DRAFTS_PANEL = OpsPanel(
       slug="drafts",
       title="Drafts",
       template_name="blog/ops/drafts.html",
       build=build_drafts_panel,
       permission="blog.view_post",
   )
   ```

2. Write the template. It holds only what goes below the heading:

   ```django
   <p>{{ drafts }} draft{{ drafts|pluralize }}</p>
   ```

3. Register the panel in the `ready` method of your app's `AppConfig`:

   ```python
   from blog.services.drafts_panel import DRAFTS_PANEL
   from core.services.ops_dashboard import register_panel

   register_panel(DRAFTS_PANEL)
   ```

Panels appear in the order of `INSTALLED_APPS`. Leave out `permission` to show one to all
staff, and set `refresh_seconds` to change how often it refreshes.

Every open dashboard runs the function at each refresh, so keep it quick, and do not call
other services from it.
