# 0004. Partial page updates with htmx 4

- Status: Accepted
- Date: 2026-12-22
- Issue: #97, built in #85
- Deciders: `j01101111sh`

## Context

Sorting, filtering and paging a list, and refreshing a dashboard panel (#94),
should not reload the whole page. Django renders the pages, and
[template partials](https://docs.djangoproject.com/en/6.1/ref/templates/language/#template-partials)
let a view render one named part of a template.

Constraints:

- Any library is bundled by Vite ([0001](0001-frontend-build-with-vite.md)) and
  must work under a content security policy without `unsafe-inline` or
  `unsafe-eval`.
- Links and forms must keep working without JavaScript.

## Options considered

### htmx 4

- Pro: HTML attributes cover links, forms, browser history and polling, so most
  pages need no JavaScript of their own.
- Pro: it sends a header that says whether a request wants part of a page or all
  of it.
- Pro: loading styles do not need an inline `<style>` element.
- Con: 4.0 came out in August 2026. npm still installs 2.x by default; 4.x is
  under the `next` tag.

### htmx 2

- Pro: the default npm version, with a long record.
- Con: its bundle contains `eval(` and `new Function(`, so the build check in
  0001 would have to be weakened.
- Con: it adds an inline `<style>` element unless told not to.
- Con: starting on it means a major upgrade later.

### A small helper of our own

- Pro: no dependency.
- Con: the project would own history, overlapping requests, focus and polling.

### A client-side framework

- Pro: suits highly interactive pages.
- Con: needs an API and a second way to render pages, which most pages here do
  not justify.

## Decision

Use htmx 4, pinned to an exact version and bundled by Vite. A view returns a
template partial when htmx asks for part of a page, and the full page otherwise.

## Consequences

- Install it by exact version. An unpinned `npm install htmx.org` gives 2.x.
- Choosing between the partial and the full page belongs in one shared view mixin,
  based on the `HX-Request-Type` header.
- Those responses send `Vary: HX-Request-Type`. Without it, the browser can show
  a cached fragment as a whole page after Back.
- Templates do not use the features that evaluate strings as code: `hx-on:*`,
  `js:` and `javascript:` values, and `[...]` trigger filters. A test should scan
  the templates for them.
- Links and forms keep a normal `href` or `action`, so they work without
  JavaScript.
- Charts are not covered. A project that needs them records its own choice.

## Validation

cfb-poll-share tested htmx 4.0.2 in Chromium under a strict policy, including
Back and pages without JavaScript, and found no violations; see its
[ADR 0004](https://github.com/j01101111sh/cfb-poll-share/blob/main/docs/adr/0004-partial-updates-and-charts.md).
The npm tags, and `eval(` and `new Function(` in htmx 2.0.11, were checked again
for this record. Nothing is built in this repository yet.
