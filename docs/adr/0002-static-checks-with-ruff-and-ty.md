# 0002. Static checks with ruff, strict ty and django-types

- Status: Accepted
- Date: 2026-12-22
- Issue: #97, built in #78 and #103
- Deciders: `j01101111sh`

## Context

The template should catch type errors and style problems before review, with
rules strict enough that a new project does not have to tighten them later. It
used mypy with django-stubs, and a smaller set of ruff rules.

## Options considered

### mypy with django-stubs

- Pro: the most complete Django types.
- Con: much of their precision comes from a mypy plugin, which has to load the
  project's settings to run.
- Con: slower than ty, and a separate tool family from ruff and uv.

### ty with django-stubs

- Pro: keeps the more complete types.
- Con: ty does not load mypy plugins, so managers, querysets and model fields
  lose the precision the plugin adds.

### ty with django-types

[django-types](https://github.com/sbdchd/django-types) is a fork of django-stubs
that works without a plugin.

- Pro: managers and querysets are typed with ty as it is.
- Con: fewer maintainers, and some dynamic code needs explicit annotations.

## Decision

Use ty with every rule set to `error`, and django-types for Django. Use ruff for
linting and formatting, including docstrings and annotations on every function,
tests included.

## Consequences

- A suppression names its rule and gives a reason:
  `# ty: ignore[rule]  # reason` or `# noqa: CODE  # reason`. ty and ruff reject
  suppressions without a rule, and a pre-commit hook rejects those without a
  reason.
- A bare `type: ignore` does nothing.
- `random` is banned; use `secrets`.
- A new package without types needs a stubs package in the dev group, or a
  suppression with a reason.
- A ty release can add rules, and `all = "error"` turns them on, so updating ty
  can need code changes.
- Reconsider this if ty gains plugin support, or django-types falls behind
  Django.

## Validation

The `ruff` and `types` CI checks pass with these settings, and
`config/tests/test_tooling_config.py` fails if ty is loosened. The comparison of
type packages comes from cfb-poll-share's
[ADR 0002](https://github.com/j01101111sh/cfb-poll-share/blob/main/docs/adr/0002-static-checks-ruff-ty-django-types.md).
