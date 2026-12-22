---
paths:
  - "templates/**"
  - "**/templatetags/**"
  - "frontend/**"
  - "vite.config.ts"
  - "package.json"
---

# Front end and templates

- Read `docs/frontend.md` first. It lists the shared components, classes and colours.
- After a change, run `scripts/check.sh frontend`. It checks the types and builds
  `static/dist/`, which git ignores.
- The content security policy is strict: no inline `<script>`, `<style>` or `style`
  attributes, and nothing from another host. See `docs/csp.md`.
- Write Tailwind class names in full. Names joined from parts are not found.
- Use the named colours, such as `bg-surface` and `text-ink`, not `dark:` classes.
- Links and forms must work without JavaScript. Do not use `hx-on:*`, `js:` values or
  `[...]` trigger filters.
- Pages must work at 360 px wide and with a keyboard alone. Give controls a target of at
  least 44x44 px.
