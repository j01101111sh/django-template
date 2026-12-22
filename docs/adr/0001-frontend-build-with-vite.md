# 0001. Build the front end with Vite

- Status: Accepted
- Date: 2026-12-22
- Issue: #97, built in #85
- Deciders: `j01101111sh`

## Context

Django renders the pages. Today they load Bootstrap and its icons from a CDN and
use inline scripts, which a strict content security policy (#86) would block.
#85 replaces them with a small amount of TypeScript and a Tailwind CSS 4
stylesheet, served by the app itself.

Constraints:

- The policy will allow scripts and styles from the site itself, with no
  `unsafe-inline`, no `unsafe-eval` and no third-party host. The build must not
  need inline code, `data:` URLs or `eval`.
- Node must not be needed at runtime, so files are built while the Docker image
  is built.
- File names carry a content hash so browsers can cache them for good. Django has
  to find those names without running Node.

## Options considered

### Vite with `@tailwindcss/vite`

- Pro: it can write a [manifest](https://vite.dev/guide/backend-integration)
  that maps source files to hashed ones, in a format documented for server
  frameworks.
- Pro: styles and TypeScript share one configuration and one watch mode, and
  Tailwind publishes the plugin itself.
- Con: more packages than esbuild alone.
- Con: its development server injects a client script, which the policy would
  block.

### esbuild with the Tailwind CLI

- Pro: few packages and a fast build.
- Con: no ready-made manifest. The project would write its own and hash the
  Tailwind output separately.
- Con: two tools, two watch processes and two configurations.

### No build: keep a CDN, or commit the library files

- Pro: nothing to install.
- Con: a CDN means allowing a third-party host in the policy.
- Con: committed libraries are updated by hand, and there is no TypeScript or
  Tailwind.

## Decision

Use Vite 8 with `@tailwindcss/vite`, in build mode only. It writes hashed files
and a manifest to `static/dist/`, and Django template tags read the manifest.

## Consequences

- Node is needed to develop the front end and to build the image, not to run the
  app.
- Vite removes types without checking them, so CI runs the TypeScript compiler
  as a separate check.
- The development server and hot reloading are not used. In development,
  `vite build --watch` rebuilds on change.
- The build must fail on output the policy would block: `data:` URLs in styles,
  `eval` and `new Function`. Asset inlining is off.
- `static/dist/` is not committed.

## Validation

cfb-poll-share builds its front end this way, following its
[ADR 0001](https://github.com/j01101111sh/cfb-poll-share/blob/main/docs/adr/0001-frontend-build-with-vite.md),
which compared the first two options. Nothing is built in this repository yet;
#85 adds the tests.
