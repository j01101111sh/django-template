# Testing

```sh
uv run pytest
```

The tests use the database and cache that your environment or `.env` configures, in a
separate test database. CI runs them twice: on PostgreSQL with Redis, and on SQLite
without. [ci.md](ci.md#running-the-checks-locally) shows how to do the same.

The [browser tests](e2e.md) are separate, because they need a built image.

Useful options while you work:

| Command | Use |
| --- | --- |
| `uv run pytest --no-cov accounts` | some of the tests; without `--no-cov` they fail the coverage minimum |
| `uv run pytest --no-cov -n 0 -s` | one process, for a debugger or `print` |
| `uv run pytest --create-db` | build the test databases again, after changing a migration |

## Parallel runs

One process per CPU core runs the tests, each with its own database. So a test must not
depend on another test, on the order, or on a fixed file or port.

## No network

A test that opens a connection or looks up a host name fails with a `SocketBlockedError`
or `SocketConnectBlockedError`. The servers in `DATABASE_URL` and `REDIS_URL` are the only
exceptions. [pytest-socket](https://github.com/miketheman/pytest-socket) does the
blocking, and `core/tests/support/network.py` decides what is allowed.

Replace calls to other services with recorded answers. A test that starts its own local
server, for example with `live_server`, needs this marker:

```python
@pytest.mark.enable_socket
```

Programs that a test starts are not blocked.

## Factories

Every model has a [factory](https://factoryboy.readthedocs.io/) in its app's
`tests/factories/`, named after the model. A test fails if one is missing.

```python
from accounts.tests.factories import DEFAULT_PASSWORD, UserFactory

user = UserFactory.create()
staff = UserFactory.create(is_staff=True)
client.login(username=user.username, password=DEFAULT_PASSWORD)
```

Give a factory only the values that the test is about.

## Fixed time

Test anything that depends on the time with a stopped clock:

```python
def test_a_link_expires(clock):
    url = make_link()
    clock.shift(timedelta(days=2))
    assert is_expired(url)
```

| Tool | Use |
| --- | --- |
| `clock` | a stopped clock that the test moves with `shift` or `move_to` |
| `frozen_now` | a stopped clock; the fixture is the time it shows |
| `frozen_clock(at)` in `core/tests/support/clock.py` | stop the clock at a time of your own |

Only Python's clock stops. Redis and PostgreSQL keep their own, so a value in Redis does
not expire when a test moves the clock.

## Coverage

Lines and branches both count, in Python files and templates. A run fails below either
minimum:

| Code | Minimum | Setting in `pyproject.toml` |
| --- | --- | --- |
| Everything | 93% | `fail_under` |
| `services/` | 95% | `services_cov_fail_under` |

Business logic is in `services/`, so it has the higher one. Both hold on each database,
although some code runs only on PostgreSQL. Open `htmlcov/index.html` to see what is not
covered.
