# Starting a new project

What to change by hand after you create a project from this template.

## The site's name

Set `SITE_NAME`, in the environment or in the admin. Page titles, the navigation bar, the
footer and emails all use it. See [runtime-settings.md](runtime-settings.md).

## Names to change by hand

These files cannot read `SITE_NAME`:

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
