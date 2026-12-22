# Starting a new project

What to do after you create a project from this template, in this order.

## 1. Create the repository

On GitHub, choose **Use this template → Create a new repository**. Then open it in a
[codespace or dev container](codespaces.md), or clone it.

## 2. Name the site

Set the default of `SITE_NAME` in `config/runtime_settings.py`, then run
`uv run python manage.py generate_config_reference`. Some tests expect the old default, so
change it there too. Page titles, the navigation bar, the footer and emails all use this
name. Each site can still choose its own, in the environment or
[in the admin](runtime-settings.md).

These files cannot read `SITE_NAME`, so change them by hand:

| File | Change |
| --- | --- |
| `pyproject.toml` | `name` and `description`, then run `uv lock` |
| `.devcontainer/devcontainer.json` | `name`, which the editor shows |
| `README.md` | the title and the text |
| `LICENSE` | the copyright line, or the whole license |
| `CLAUDE.md` | the first lines, which [describe the project](claude-code.md#in-a-new-project) |
| `templates/splash.html` | the text of the home page |
| `templates/base.html` | the year in the footer |
| `static/images/favicon.svg` | the icon in the browser tab |

A page describes itself to search engines with the site's name. To give it a description of
its own, fill the `meta_description` block in its template.

To change the colours, edit the `brand` values in `frontend/src/styles/main.css`. See
[frontend.md](frontend.md#colours-and-dark-mode).

## 3. Choose the database and cache

PostgreSQL and Redis are the defaults. [database-and-cache.md](database-and-cache.md) helps
you choose. For another setup, change:

- `DATABASE_URL` and `REDIS_URL` in `.env.example`
- [the dev container](codespaces.md#use-sqlite-or-go-without-redis)
- [the Compose files](compose.md#without-postgresql-or-redis), if you host with Docker

## 4. Empty the history

- Remove the entries under `Unreleased` in `CHANGELOG.md` and `UPGRADING.md`. They describe
  the template.
- Keep the [decision records](adr/README.md#starting-a-project-from-this-template) that you
  still follow.

## 5. Set up GitHub

A repository made from a template does not copy these settings:

- **Settings → Rules → Rulesets**: protect `main`, and require the
  [checks](ci.md#required-checks).
- **Settings → Pages**: choose **GitHub Actions** as the source, to
  [publish the documentation](docs-site.md#publish-it).
- After the first push to `main`, [make the image public](releasing.md#after-the-first-run)
  if others should be able to pull it.

## 6. Build your own part

Create an app at the repository root, laid out like `blog/`, and add it to `INSTALLED_APPS`
in `config/settings/base.py`. Add its pages to the navigation in
`core/services/navigation.py`.

If you do not want announcements, set the default of `FEATURE_ANNOUNCEMENTS` in
`config/runtime_settings.py` to off. See
[feature switches](runtime-settings.md#feature-switches).

Before your first pull request, read the
[definition of done](definition-of-done.md).
