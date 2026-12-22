# Notifications

Signed-in people have an inbox at `/notifications/`. The bell in the header links to it and
shows how many are unread. There is no email and no background worker: a notification is a
database row, saved by the request that causes it.

| Kind | Who gets it | When |
| --- | --- | --- |
| Your password was changed | the account's owner | they change it, use a reset link, or staff change it |
| Too many failed sign-ins | every active member of staff | a [lockout](accounts.md#failed-sign-ins) starts, at most once in each clock hour |

People open, mark as read and delete their own notifications. Nobody sees another person's,
staff included. Under **Settings** in the inbox, each kind has a switch. All are on at first.

The staff notification links to the account events in the admin, which need the permission
to view them.

## Switch it off

Set the [runtime setting](runtime-settings.md#feature-switches) `FEATURE_NOTIFICATIONS` to
off. No notifications are created, the inbox returns 404 and the bell is hidden. Existing
notifications are kept.

## How long they are kept

| Variable | Default | Meaning |
| --- | --- | --- |
| `NOTIFICATION_MAX_AGE_DAYS` | `90` | days to keep a notification |
| `NOTIFICATION_MAX_PER_USER` | `200` | how many to keep for each person |

Each new notification deletes that person's old ones past either limit, read or not. `0`
turns a limit off. Someone who gets no new notifications keeps their old ones.

## Send one

```python
from django.db import transaction

from notifications.models import NotificationKind
from notifications.services.notify import notify, notify_staff

with transaction.atomic():
    order.save()
    notify(
        order.customer,
        NotificationKind.ORDER_SENT,
        title="Your order is on its way",
        link=order.get_absolute_url(),
    )
```

`notify_staff` takes the same arguments without the person, and sends to every active
member of staff. `accounts/services/account_notices.py` has a working example of each.

- **Use the same transaction as the change.** Then both are saved, or neither is.
- **Limit what can repeat** with a `dedupe_key`. A person gets no second notification with
  the same key while they still have the first. Put the date or hour in the key to allow
  one per day or hour. Always do this for something a visitor can cause.
- **Link only to this site.** `link` is a path; anything else raises `ValueError`.
- **Write plain text**, without passwords, tokens or keys.

To add a kind, add it to `NotificationKind` in `notifications/models/kind.py`, and to
`STAFF_KINDS` if only staff get it. Then run `makemigrations`. Its label is the text beside
its switch.
