# Front end

The TypeScript and Tailwind sources are in `frontend/src/`. Vite builds them into
hashed files in `static/dist/`, with a `manifest.json` that Django reads to link
the right ones. Node is needed to build, never to run the app. The decisions are in
[ADR 0001](adr/0001-frontend-build-with-vite.md) and
[ADR 0004](adr/0004-partial-updates-with-htmx.md).

## Commands

Use the Node version in `.nvmrc`; 22.12 or later also works.

| Command | What it does |
| --- | --- |
| `npm ci` | installs the versions in `package-lock.json` |
| `npm run build` | builds `static/dist/` |
| `npm run dev` | builds again whenever a source or template changes |
| `npm run typecheck` | checks the types, which the build does not |

Git ignores `static/dist/`, so build once before you start the server. Without it,
pages fail with an error that says to run `npm run build`. The Docker image builds
its own copy, and the tests use a recorded manifest.

## Files

| File | Purpose |
| --- | --- |
| `frontend/src/main.ts` | loaded on every page; starts htmx, the theme button and toasts |
| `frontend/src/head.ts` | runs before the page is drawn, to apply the saved theme |
| `frontend/src/styles/main.css` | design tokens and shared classes |

To give a page its own script, add the file to `entries` in `vite.config.ts` and
load it in the page's `extra_js` block:

```django
{% load frontend %}
{% frontend_entry "frontend/src/chart.ts" %}
```

## Rules

- Use no inline `<script>`, `<style>` or `style` attributes, and nothing from another
  host. A test checks the templates, and the build fails on `eval`, `new Function`
  and `data:` URLs in styles.
- Write Tailwind class names in full. It only finds whole names in templates and
  TypeScript files, not names joined from parts.
- Links and forms must work without JavaScript.

## Colours and dark mode

Pages follow the system theme until the visitor uses the button in the header.
Their choice is kept in the browser.

Use the named colours, such as `bg-surface`, `text-ink`, `text-ink-muted`,
`border-line` and `bg-brand`. Each has a light and a dark value in `main.css`, so
pages need no `dark:` classes. Change the `brand` colours there to restyle the site.

## Components

Staff can see them all at `/ui-kit/`. Each file in `templates/ui/` starts with a
comment that lists its variables.

| Partial | Use |
| --- | --- |
| `ui/nav.html` | the main navigation; add links to `PRIMARY_NAV` in `core/services/navigation.py` |
| `ui/account_menu.html` | the signed-in user's links, in the header and in the menu |
| `ui/notification_bell.html` | the link to the inbox, with the unread count |
| `ui/data_table.html#data_table` | a table from `core.services.tables.build_table()` |
| `ui/pagination.html#pagination` | previous and next links for a `Page` |
| `ui/form_fields.html#form_fields` | a form's fields, help text and errors |
| `ui/empty_state.html#empty_state` | shown in place of content that is not there yet |
| `ui/toast.html#toasts` | Django's messages; the base layout already includes it |
| `ui/drawer.html#drawer` | a panel that slides in from the side |

```django
{% include "ui/pagination.html#pagination" with page_obj=page_obj %}
```

The shared classes are `btn` with `btn-primary`, `btn-secondary` or `btn-danger`,
`btn-icon`, `card`, `link`, and `markdown` for HTML rendered from Markdown.

## Updating part of a page

The announcements list and the UI kit table do this:

1. Wrap the region in a template partial whose only element has an `id`:

   ```django
   {% partialdef post_results inline %}
     <div id="posts">…</div>
   {% endpartialdef %}
   ```

2. Add `HtmxPartialMixin` from `core.views.htmx_partial` before the generic view, and
   set `partial_name = "post_results"`. It also sends the `Vary` header that keeps
   Back working.
3. Pass `region="posts"` to the pagination or table component.

If the server answers with a whole page instead, such as the login page after a
session ends, `frontend/src/full-page.ts` opens it as a normal page.

htmx is pinned to an exact 4.x version, because npm's default is still 2.x. Do not
use `hx-on:*`, `js:` values or `[...]` trigger filters; a test rejects them.
