# Changelog

What changed for people who run or build on this project. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
[docs/releasing.md](docs/releasing.md) explains versions and how to make a release, and
[UPGRADING.md](UPGRADING.md) what to do before you upgrade.

## Unreleased

### Added

- An operations dashboard for staff at `/ops/`, with panels that apps can add to.
- In-app notifications, with an unread count in the header and a switch for each kind.
- A self-hosting guide, a guide to starting a project, and a documentation site that can be
  published to GitHub Pages.
- The first administrator from environment variables or a one-time setup link, invite links,
  and a limit on open sign-up.
- Docker images for amd64 and arm64 in the GitHub Container Registry, and the version and
  commit in the footer.
- Docker Compose files for hosting and development, with scheduled backups.
- Account menu, password pages, password reset links, account deletion, limits on failed
  sign-ins and a log of account events.
- Settings that staff can change in the admin, and switches for features.
- `/healthz` and `/readyz` for health checks.
- Structured logs, and optional error reporting to Sentry.
- A content security policy, and options for HTTPS.
- A dev container with PostgreSQL and Redis.

### Changed

- People need an invite to join, unless `REGISTRATION_MODE` is `open`.
- The site's address is set once, in `APP_BASE_URL`, which production sites need.
- PostgreSQL and Redis are the defaults. SQLite, and running without Redis, are supported.
- Pages are built with Tailwind, TypeScript and htmx instead of Bootstrap.
- The apps are named `core` and `accounts` instead of `projname` and `users`.
- The Docker image runs as an unprivileged user and prepares the database when it starts.
- Django 6.1, and Python 3.15 in the image.
- Without Redis, the cache table is named `database_cache` instead of `my_cache_table`.
