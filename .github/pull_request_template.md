<!-- markdownlint-disable-file MD041 -->
<!-- One issue per PR. Title it with what the change does. -->

Closes #

## What changed

<!-- A short summary of the change and why it is shaped this way. -->

## How to test by hand

<!-- Steps a reviewer can follow, with expected results. -->

1.

## Unsure about

<!-- Open questions, trade-offs, or anything you want a second opinion on.
Write "Nothing" if there is nothing. -->

## New dependencies

<!-- For each package added, say why it is needed.
Write "None" if there are none. -->

## Definition of Done

<!-- From docs/definition-of-done.md. Tick each item, or mark it N/A with a
reason. -->

### Scope

- [ ] The PR closes exactly one issue (`Closes #N`) and has no unrelated
      refactors.
- [ ] The branch is named `<issue-number>-<short-slug>` and the PR title says
      what the change does.
- [ ] Every acceptance criterion in the issue is met, or the PR says which
      ones are not and why.

### Quality checks

- [ ] `scripts/check.sh` passes, or the PR names the step that fails and why
      the cause is outside this change.
- [ ] The required CI checks pass, on both PostgreSQL and SQLite.

### Tests

- [ ] New behaviour ships with tests in the same PR.
- [ ] A bug fix adds a regression test that fails before the fix.
- [ ] No existing test was deleted, skipped or weakened to make it pass.
- [ ] Tests never touch the network.
- [ ] Time-dependent logic is tested at a fixed time, not the real clock.
- [ ] New views have permission tests for each kind of user they treat
      differently, such as owner, other user, staff and anonymous.

### Code conventions

- [ ] Each model, view, form and service has its own module, and business
      logic, including permission checks, is in `services/`.
- [ ] Every function and method has a docstring, tests included.
- [ ] Every lint or type suppression names its rule and gives a reason.
- [ ] Logging uses `logging.getLogger(__name__)`, and nothing logs keys,
      tokens or passwords.
- [ ] Tokens and other unguessable values use `secrets`, never `random`.
- [ ] New settings are read through the typed `env` helper and added to
      `.env.example`, and `docs/configuration.md` is regenerated.
- [ ] No secrets are committed.
- [ ] Datetimes are timezone-aware and stored in UTC.
- [ ] Migrations run on both PostgreSQL and SQLite.
- [ ] Each new dependency is justified in the PR.

### Templates and UI

- [ ] No new inline `<script>`, `<style>` or `style` attributes.
- [ ] Pages work at 360 px wide, and with a keyboard alone.
- [ ] Links and forms work without JavaScript.

### Documentation

- [ ] A decision that later work must follow is recorded in `docs/adr/`.
- [ ] Changes that users or operators will notice update the docs.
- [ ] The PR says what changed, how to test it by hand, and anything the
      author is unsure about.
