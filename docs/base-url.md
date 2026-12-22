# Site address

`APP_BASE_URL` is the address people type to reach the site. The settings that depend on
it follow from it, so moving the site changes one variable.

| Variable | Default | Meaning |
| --- | --- | --- |
| `APP_BASE_URL` | `http://localhost:8000` | scheme, host and port; required in production |
| `EXTRA_ALLOWED_HOSTS` | empty | other hosts that reach the same site, separated by commas |
| `TRUST_PROXY_HEADERS` | `true` | whether an `https` site believes `X-Forwarded-Proto` |

## Examples

| Site | `APP_BASE_URL` |
| --- | --- |
| Your own computer | `http://localhost:8000` |
| Home network | `http://192.168.1.20:8000` |
| Railway | `https://NAME.up.railway.app`, or your own domain |
| Behind Caddy, nginx or Traefik | `https://www.example.com` |

If `example.com` reaches the site as well as `www.example.com`, set
`EXTRA_ALLOWED_HOSTS=example.com`.

## What follows from it

| Django setting | Value |
| --- | --- |
| `ALLOWED_HOSTS` | the host, and each extra host |
| `CSRF_TRUSTED_ORIGINS` | the address, and each extra host with the same scheme. An extra host without a port gets the same port |
| `SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE` | on for `https` |
| `SECURE_PROXY_SSL_HEADER` | `X-Forwarded-Proto`, for `https` with `TRUST_PROXY_HEADERS` on |

With an `https` address, the cookies are sent over HTTPS only. Nobody can log in through
a plain `http://` address of the same site.

In development, `localhost` and the addresses of GitHub Codespaces also work, whatever
the variables say. `/healthz` and `/readyz` answer on [any host](health.md).

## Behind a proxy

A proxy that handles HTTPS passes plain HTTP to the app, and says in
`X-Forwarded-Proto` what the browser used. The proxy has to replace any value the
browser sent, or anyone can claim to use HTTPS. Caddy, Traefik and Railway do. For nginx,
add:

```nginx
proxy_set_header Host $host;
proxy_set_header X-Forwarded-Proto $scheme;
proxy_set_header X-Forwarded-For $remote_addr;
```

Also set `CLIENT_IP_HEADER`, so that
[failed sign-ins are limited per visitor](accounts.md#the-visitors-address-behind-a-proxy).

If no proxy sets the header, set `TRUST_PROXY_HEADERS=false`.

## Errors at startup

The app stops with a message such as `APP_BASE_URL is invalid` if the address has no
scheme, or has a path, a wildcard, a user name or a password. A site under a path, such
as `https://example.com/app/`, is not supported.
