# Runtime settings

Most settings are read once at startup. Staff can change the ones here while the app
runs, under **Core → Runtime settings** in the admin.

Each value comes from the first of these that has one:

1. The **environment** variable of the same name. The admin then shows the setting as
   locked.
2. The **database**, where the admin saves it.
3. The **default** in the code.

An empty variable counts as unset, so the blank lines in `.env.example` leave these
settings to the admin. All of them are listed in the
[configuration reference](configuration.md#runtime-settings).

**Reset** in the admin deletes the saved value, so the default applies again.

An invalid value in the environment stops startup. An invalid value in the database,
which can only happen if the setting's definition changes later, is ignored with a
warning.

## Use a setting

```python
from core.services import runtime_settings

name = runtime_settings.get_str("SITE_NAME")
```

`get_int` and `get_bool` do the same for the other types, and `resolve` also says where
the value came from. Read the value each time you need it. A copy kept in a module
constant would not change with the admin.

Templates already have `site_name`.

## Add a setting

Add a `RuntimeSetting` to `config/runtime_settings.py` and a blank line to
`.env.example`, then run `uv run python manage.py generate_config_reference`. It needs
no migration. Use `choices` to limit a text setting to certain values.

To save a value from code, call `runtime_settings.save(key, raw)`, which checks and
encrypts it.

## Secret settings

Mark a setting `secret=True` to encrypt it in the database and keep it out of the admin
pages and the logs. No setting in the template is secret yet.

Saving one needs `FIELD_ENCRYPTION_KEY`. The Docker image generates it when `/data` is
[a volume](docker.md#secret-keys). Anywhere else, generate it once and back it up:

```sh
uv run python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

If the key is lost or changed, saved secrets cannot be read. They count as unset, a
warning is logged, and staff have to enter them again.

## Feature switches

A feature is a boolean setting, named `FEATURE_*`, plus the pages it owns. While it is
off:

- its pages return 404, for staff too;
- its links are hidden;
- its data is kept, and still appears in the admin if it did before.

The template has `FEATURE_ANNOUNCEMENTS` and `FEATURE_NOTIFICATIONS`. To add another:

1. Add the `FEATURE_*` setting, as above.
2. Add a `Feature` to `core/services/features.py` with the names of its URLs.
3. Wrap its links in `{% if features.your_feature %}`.
4. If it works in the background, check `features.is_enabled("your_feature")` there.

## Caching

Saved values are cached together, and the cache is cleared when one changes, so every
process sees a change on its next page. `QuerySet.update()` and `bulk_create()` skip
that step: call `runtime_settings.invalidate_cache()` after them.

If the cache is down, values are read from the database. If the database is down too,
the defaults apply, so error pages still work.
