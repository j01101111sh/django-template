# Accounts

The first administrator, who can join, logging in, passwords, deleting an account, and the
log of account events. The pages are under `/users/`. No mail server is needed.

## The first administrator

A new site has no accounts. Create the administrator in one of two ways.

**From the environment.** Set both variables and start the container. When it finds no
administrator, it creates this one:

| Variable | Meaning |
| --- | --- |
| `ADMIN_USERNAME` | the username |
| `ADMIN_PASSWORD` | the password, which has to pass the usual password rules |

Remove `ADMIN_PASSWORD` once you have logged in. An account that exists is never changed.
If the username is taken or the password is too weak, the site still starts, and the log
says what is wrong.

**With a setup link.** Print a link, open it, and choose the details there:

```sh
docker compose exec web python manage.py create_setup_link
```

The link works once, for 24 hours. A new one replaces the last, and none works once the
site has an administrator. It appears in your terminal only, never in the log.

`manage.py createsuperuser` works as well, and is the way to add an administrator later.
An administrator is an active superuser.

## Who can join

`REGISTRATION_MODE` is a [runtime setting](runtime-settings.md), so staff can change it in
the admin:

| Mode | Sign-up page | Invite links |
| --- | --- | --- |
| `invite_only` (default) | closed | work |
| `open` | open to anyone | work |
| `disabled` | closed | do not work |

Staff can add users in the admin in every mode.

### Invite links

In the admin, open **Invites** and add one. Choose how many accounts it can create (empty
for no limit) and how long it works, from 1 day to 1 year. Copy the link from the message
that appears. Only a hash of it is saved, so it cannot be shown again.

To stop a link, select the invite and run **Revoke selected invites**. Accounts that were
created with it stay. A link keeps working when the person who made it leaves, so revoke
theirs if you need to.

| Permission, with staff status | Allows |
| --- | --- |
| Can add invite | creating links |
| Can change invite | revoking anyone's links |
| Can view invite | seeing the list |

Links that are expired, revoked, used up or made up all get the same page.

### The limit on open sign-up

In `open` mode, one address can create a few accounts in each window. Invite links have no
such limit.

| Variable | Default | Meaning |
| --- | --- | --- |
| `SIGNUP_MAX_PER_IP` | `5` | accounts per IP address in each window |
| `SIGNUP_WINDOW_SECONDS` | `3600` | length of the window, from the first account |

Behind a proxy, set [`CLIENT_IP_HEADER`](#the-visitors-address-behind-a-proxy) too.
Otherwise the site cannot tell visitors apart, and all of them share one limit.
Email addresses are not verified.

## Failed sign-ins

After too many failures, further sign-ins are refused for a while, even with the right
password. This covers the login page and the admin.

| Variable | Default | Meaning |
| --- | --- | --- |
| `LOGIN_MAX_FAILURES_PER_USERNAME` | `5` | failures before a username is locked out |
| `LOGIN_MAX_FAILURES_PER_IP` | `20` | failures before an IP address is locked out |
| `LOGIN_FAILURE_WINDOW_SECONDS` | `900` | seconds until a lockout ends, from the first failure |
| `CLIENT_IP_HEADER` | empty | header that holds the visitor's address; see below |

- A successful sign-in or a new password through a reset link clears the username's
  failures, but not those of the address.
- Unknown usernames are locked out like known ones, so a lockout does not tell who has an
  account.
- Someone who knows a username can keep it locked out by failing on purpose. A reset link
  ends the lockout. If it happens often, raise the limit per username.
- An IPv6 network (`/64`) counts as one address.
- The counters are in the [cache](database-and-cache.md). Emptying it ends every lockout.

### The visitor's address behind a proxy

Behind a proxy, every request comes from the proxy's address. Name the header in which
the proxy passes on the visitor's:

| Proxy | `CLIENT_IP_HEADER` |
| --- | --- |
| Railway | `X-Real-IP` |
| Caddy, Traefik | `X-Forwarded-For` |
| nginx | `X-Forwarded-For`, set as in [base-url.md](base-url.md#behind-a-proxy) |
| None | leave it empty |

If the header holds a list, the app uses the last address, which the nearest proxy
added. With two proxies in a row, that is the other proxy, so use a header that holds only
the visitor's address. Never name a header that the proxy does not set itself: visitors
could then send any address.

On an `https` site without the variable, sign-ins are limited per username only, all
visitors share one [sign-up limit](#the-limit-on-open-sign-up), and the log has no
addresses. `manage.py check --deploy` warns about it.

## Forgotten passwords

A reset link works once, for 24 hours. It also stops working when the person logs in or
their password changes.

**From staff.** In the admin, open **Users**, select one user and run **Create a password
reset link**. Pass on the link that appears. Staff need the permission to change users, and
only a superuser can do this for a superuser.

**By email.** Set `EMAIL_URL`, and the login page shows **Forgot your password?**

| Variable | Example |
| --- | --- |
| `EMAIL_URL` | `smtp://user:password@smtp.example.com:587`, or `smtps://…:465` |
| `DEFAULT_FROM_EMAIL` | `Example <hello@example.com>` |

Write special characters in the user name or password as `%` codes, such as `%40` for
`@`. `EMAIL_URL=console:` prints the mail in the terminal.

The page gives the same answer whether or not an account exists. It sends at most 3 links
per email address and 10 per IP address in each window of `LOGIN_FAILURE_WINDOW_SECONDS`.

## Notifications about accounts

Whoever gets a new password is [notified](notifications.md), and staff are when a
lockout starts.

## Deleting an account

Members delete their own account from **Edit Profile**, with their password. It is gone
for good, with everything that cascades from it.

Two accounts have to stay: the only active superuser, and one that owns something a model
protects (`on_delete=models.PROTECT`), such as an announcement.

When you add a model that points at a user, choose its `on_delete` with this in mind.

## Audit log

Staff with permission see it in the admin under **Account events**. Nobody can change it
there. It records:

- accounts created and deleted
- sign-ins, sign-outs, failed sign-ins and lockouts
- password changes, reset links created or emailed, and resets
- invites created and revoked

Each event has the time, the account, the address, and the member of staff if someone else
did it. Events of a deleted account stay, under its number. A username that matches no
account is not kept, because people type passwords into that field by mistake.

To record another kind of event, add it to `AccountEventKind` and call
`accounts.services.audit_log.record_event`.

Events are kept until you delete them. This deletes those older than a year:

```sh
docker compose exec web python manage.py shell -c "
from datetime import timedelta
from django.utils import timezone
from accounts.models import AccountEvent
AccountEvent.objects.filter(occurred_at__lt=timezone.now() - timedelta(days=365)).delete()"
```
