# Documentation site

[Sphinx](https://www.sphinx-doc.org/) builds the pages in `docs/` into a site. They are
ordinary Markdown, so they also read well on GitHub.

## Build it

```sh
uv run sphinx-build -W --keep-going docs docs/_build/html
```

Then open `docs/_build/html/index.html`. `scripts/check.sh docs` runs the same build, and
so does the `docs` job in [CI](ci.md).

Every warning fails the build. It finds:

- a link to a page, heading or file that does not exist
- a page that is missing from the lists in `docs/index.md`

It does not open links to other websites.

## Add a page

1. Create the file in `docs/`, with one `#` heading at the top.
2. Add its name to one of the `toctree` lists in `docs/index.md`. Decision records are
   listed by themselves.

Link to other pages by file name, such as `[Accounts](accounts.md)`, and to files outside
`docs/` with `../`. On the site, those lead to the file on GitHub.

## Publish it

`.github/workflows/docs-pages.yml` publishes the site to GitHub Pages. It does nothing
until you turn Pages on:

1. In the repository, open **Settings → Pages**.
2. Under **Build and deployment**, choose **GitHub Actions** as the source.
3. Open **Actions → Publish docs** and choose **Run workflow**.

After that, each push to `main` that changes the documentation publishes it again, at
`https://OWNER.github.io/REPOSITORY/` unless you set another domain. The site is public,
even if the repository is private.

The title comes from `name` in `pyproject.toml`.
