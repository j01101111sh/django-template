"""Sphinx configuration for the documentation site. See docs/docs-site.md."""

import os
import re
import tomllib
from pathlib import Path

from sphinx.application import Sphinx
from sphinx.util import logging

logger = logging.getLogger(__name__)

DOCS_DIR = Path(__file__).parent
# GitHub Actions sets this. Elsewhere, links to files outside docs/ lead nowhere.
REPOSITORY = os.environ.get("GITHUB_REPOSITORY", "OWNER/REPOSITORY")
# A Markdown link to a file outside docs/, such as [the upgrade notes](../UPGRADING.md).
OUTSIDE_LINK = re.compile(r"\]\(\.\./(?P<path>[^)#\s]+)(?P<anchor>#[^)\s]*)?\)")

with (DOCS_DIR.parent / "pyproject.toml").open("rb") as pyproject:
    project = tomllib.load(pyproject)["project"]["name"]

extensions = ["myst_parser"]
source_suffix = {".md": "markdown"}
root_doc = "index"
exclude_patterns = ["_build"]

# The checklists, and links to headings.
myst_enable_extensions = ["tasklist"]
myst_heading_anchors = 3

html_theme = "furo"
html_show_copyright = False
html_title = f"{project} documentation"
html_favicon = "../static/images/favicon.svg"


def link_outside_files(app: Sphinx, docname: str, source: list[str]) -> None:
    """Point links to files outside ``docs/`` at the repository on GitHub.

    The site does not hold those files. A link to one that does not exist is a warning,
    which fails the build like any other broken link.
    """
    page_dir = Path(app.srcdir, docname).parent

    def replace(match: re.Match[str]) -> str:
        """Return the link with its address on GitHub."""
        target = (page_dir / ".." / match["path"]).resolve()
        if target.is_relative_to(DOCS_DIR):
            return match[0]
        if not target.exists():
            logger.warning("broken link: ../%s", match["path"], location=docname)
        path = target.relative_to(DOCS_DIR.parent)
        anchor = match["anchor"] or ""
        return f"](https://github.com/{REPOSITORY}/blob/main/{path}{anchor})"

    source[0] = OUTSIDE_LINK.sub(replace, source[0])


def setup(app: Sphinx) -> None:
    """Register the link conversion with Sphinx."""
    app.connect("source-read", link_outside_files)
