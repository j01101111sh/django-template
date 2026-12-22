"""Template filter that renders Markdown safely."""

from django import template
from django.template.defaultfilters import stringfilter

from blog.services.markdown_text import render_markdown

register = template.Library()


@register.filter()
@stringfilter
def markdown_format(value: str) -> str:
    """Convert a markdown string to HTML and sanitize it.

    Args:
        value (str): The markdown text to convert.

    Returns:
        str: The converted and sanitized HTML string, marked as safe.
    """
    return render_markdown(value)
