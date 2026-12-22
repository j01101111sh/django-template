"""The content security policy that every page is served with. See docs/csp.md."""

from django.utils.csp import CSP

type Policy = dict[str, list[str]]


def content_security_policy() -> Policy:
    """Return the site's policy, as a new object that a view may change.

    Every script, style, image and font is a file of this site. The front end build
    refuses output that would need more (vite.config.ts).
    """
    return {
        "default-src": [CSP.SELF],
        "script-src": [CSP.SELF, CSP.NONCE],
        "style-src": [CSP.SELF, CSP.NONCE],
        "object-src": [CSP.NONE],
        # No page uses <base>, so an injected one cannot redirect relative links.
        "base-uri": [CSP.NONE],
        "form-action": [CSP.SELF],
        "frame-ancestors": [CSP.NONE],
    }
