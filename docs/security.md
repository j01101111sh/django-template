# Security settings

What the app does by itself, and what you choose. Host names, cookies and proxies are in
[base-url.md](base-url.md), and the content security policy in [csp.md](csp.md).

## Always on

- Cookies are sent over HTTPS only when `APP_BASE_URL` is `https`.
- Pages cannot be shown in a frame on another site.
- `X-Content-Type-Options`, `Referrer-Policy` and `Cross-Origin-Opener-Policy` are set to
  their strict values.
- Logs hide [passwords, keys and tokens](logging.md).

## Sign-ins

Failed sign-ins are limited by username and by IP address, and account events are logged.
Behind a proxy, set `CLIENT_IP_HEADER`. See [accounts.md](accounts.md).

## HTTPS options

These are off until you turn them on, because each can make the site unreachable if HTTPS
does not work. They need an `https` `APP_BASE_URL`.

| Variable | Turn it on when |
| --- | --- |
| `SECURE_SSL_REDIRECT` | the proxy does not redirect HTTP to HTTPS itself |
| `SECURE_HSTS_SECONDS` | HTTPS works. Start with `3600`, and later use `31536000`, a year |
| `SECURE_HSTS_INCLUDE_SUBDOMAINS` | every subdomain of the host uses HTTPS too |
| `SECURE_HSTS_PRELOAD` | you are going to submit the host to the [preload list](https://hstspreload.org) |

With HSTS, browsers refuse plain HTTP for the site until the time is over. You cannot
take that back from a browser that has seen it. The app does not start if the options
contradict each other, such as HSTS on an `http` site.

## Admin path

`ADMIN_URL` is the admin's path, `admin/` by default. Another one, such as `staff-7f3k/`,
keeps automated scans away from the login form. It does not replace strong passwords.

## Checking a deployment

```sh
docker compose exec web python manage.py check --deploy
```

This runs Django's own checks with your settings. CI runs them with every HTTPS option
on, and any warning fails. On your site, these can appear:

| Warnings | Reason |
| --- | --- |
| `accounts.W001` | `CLIENT_IP_HEADER` is not set on an `https` site. Set it |
| `W004`, `W008` | HSTS or the HTTPS redirect is off |
| `W005`, `W021` | HSTS is on, without subdomains or preload |
| `W012`, `W016` | the site uses `http`, so cookies cannot be limited to HTTPS |
