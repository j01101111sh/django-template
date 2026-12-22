---
paths:
  - ".github/workflows/**"
  - ".pre-commit-config.yaml"
  - "scripts/check.sh"
  - "docs/ci.md"
---

# CI

- Read `docs/ci.md` first. It lists the jobs and which of them the ruleset on `main`
  requires.
- Keep job names stable. A renamed job never reports its old check, which blocks every
  merge until a repository admin updates the ruleset.
- `scripts/check.sh` runs what CI runs. Change both together, and the table in
  `docs/ci.md`.
- The `pre-commit` job fails if a hook rewrites a file.
