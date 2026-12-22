---
paths:
  - "**/tests/**"
  - "**/conftest.py"
---

# Tests

- Read `docs/testing.md` first. It covers factories, the stopped clock, the network block
  and coverage.
- New behaviour ships with tests in the same pull request. A bug fix adds a test that fails
  before the fix.
- Never delete, skip or weaken a test to make a run pass.
- Tests run in parallel, so a test must not depend on another test, on the order, or on a
  fixed file or port.
- Tests never touch the network. Replace other services with recorded answers.
- Test anything that depends on the time with the `clock` or `frozen_now` fixture.
- Test a new view as each kind of user it treats differently, such as owner, other user,
  staff and anonymous.
- Do not call `cache.clear()`: on Redis it empties the whole database.
- Pass `--no-cov` when running some of the tests:
  `uv run pytest -q --tb=short --no-cov <path>`.
