# django-template

A template for Django projects. It has accounts, an admin, a front end build, a Docker image
and CI in place, so a new project starts with its own features.

## What it provides

### For the people who use the site

- Accounts with profiles, password changes and resets, and account deletion. People join by
  invite, or openly if you choose.
- Announcements written in Markdown, which can be switched off.
- Pages that work on phones, in light and dark, with a keyboard and without JavaScript.

### For the people who run it

- One Docker image, and Docker Compose files that start everything with one command.
- PostgreSQL and Redis by default. SQLite, and running without Redis, work too.
- Settings that staff change in the admin without a restart.
- Daily backups, health checks, structured logs and optional error reporting to Sentry.
- Limits on failed sign-ins, a log of account events and a strict content security policy.

### For the people who build it

- A dev container that is ready to use in GitHub Codespaces or VS Code.
- Strict type checks, linting, tests on both databases, and browser tests that also check
  accessibility.
- Images for amd64 and arm64, tested and published to the GitHub Container Registry.
- A [documentation site](docs/index.md), decision records, and a shared setup for Claude
  Code.

## Quick start

### Try it with Docker

```sh
git clone https://github.com/j01101111sh/django-template.git
cd django-template
docker compose up -d
docker compose exec web python manage.py create_setup_link
```

The last command prints a link that creates the administrator. The site is at
<http://localhost:8000>.

### Work on the code

Open the repository in a [codespace or dev container](docs/codespaces.md). When its setup
has finished, run `scripts/dev.sh`, open port 8000 and sign in as `admin` with the password
`admin`.

To work without a container, install [uv](https://docs.astral.sh/uv/) and the Node version
in `.nvmrc`. Copy `.env.example` to `.env`, choose a database there, then run:

```sh
./dev_setup.sh
scripts/dev.sh
```

`scripts/check.sh` runs the checks that CI runs.

## Start a project from it

1. Choose **Use this template → Create a new repository** on GitHub.
2. Set the site's name, and change the few names that cannot read it.
3. Choose the database and cache.
4. Empty the changelog and upgrade notes.
5. Protect `main` and turn on GitHub Pages in the repository's settings.
6. Add your first app.

[Starting a new project](docs/new-project.md) explains each step.

## Stack

| Area | Choice |
| --- | --- |
| Backend | Python 3.14 or later, Django 6.1, Gunicorn, WhiteNoise |
| Data | PostgreSQL or SQLite; Redis or a database table for the cache |
| Front end | TypeScript, Tailwind CSS and htmx 4, built with Vite |
| Tools | uv, ruff, ty, pytest, Playwright, pre-commit |
| Hosting | Docker, with Docker Compose or Railway |

## Documentation

| Page | For |
| --- | --- |
| [Self-hosting](docs/self-hosting.md) | running the site on your own server |
| [Upgrading](UPGRADING.md) | moving a running site to a newer version |
| [Configuration](docs/configuration.md) | every setting |
| [Definition of done](docs/definition-of-done.md) | what a pull request needs |
| [Decision records](docs/adr/README.md) | why it is built this way |
| [All pages](docs/index.md) | everything else |

## License

[MIT](LICENSE)
