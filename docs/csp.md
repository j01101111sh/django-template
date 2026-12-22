# Content security policy

Every page is sent with a policy that tells the browser to load scripts, styles, images
and fonts from this site only, and to run nothing inline. It limits what an attacker can
do with HTML they manage to put on a page. The policy is in `config/csp.py`.

| Directive | Allows |
| --- | --- |
| `default-src` | this site. Covers images, fonts and requests from scripts |
| `script-src`, `style-src` | this site, and inline elements with the request's nonce |
| `form-action` | forms that post to this site |
| `object-src`, `base-uri` | nothing |
| `frame-ancestors` | nothing: no site can show these pages in a frame |

## Writing templates

- Load scripts and styles with the tags in [frontend.md](frontend.md).
- Do not write inline `<script>` or `<style>` elements, `style="…"` attributes or
  handlers such as `onclick="…"`. A test rejects them.
- If a library leaves no other way, give the element the nonce. A `style="…"` attribute
  cannot have one:

  ```django
  <script nonce="{{ csp_nonce }}">…</script>
  ```

- Images from other sites do not load, also in announcements written in Markdown. Put
  them in `static/`.

## Allowing another site

To allow one everywhere, such as a payment provider, add it to the directive in
`config/csp.py`. To allow it on one page, change a copy of the policy for that view:

```python
from django.views.decorators.csp import csp_override

policy = content_security_policy()
policy["script-src"].append("https://js.example.com")


@method_decorator(csp_override(policy), name="dispatch")
class CheckoutView(TemplateView): ...
```

## Finding out what is blocked

The browser's console names each thing it blocked. To see the messages without blocking
anything, set `CSP_REPORT_ONLY=true` and restart. Turn it off again afterwards.
