---
name: pr-workflow
description: Branch names, issue scope, checks before pushing, pull request contents and merge rules. Use when starting a GitHub issue, creating a branch, handling an unclear issue or opening a pull request.
---

# Issues, branches and pull requests

## Start an issue

- Read the issue, the issues it depends on and any decision record in `docs/adr/` that
  covers the area.
- One issue per pull request, with no unrelated refactors. Open a new issue for other
  work you find.
- If the issue is unclear, or conflicts with `CLAUDE.md` or a decision record, ask instead
  of guessing: ask the person you are working with, or comment on the issue if nobody is
  there.
- Assign the maintainer to an issue only when it needs something from them.

## Branch and commit

- Never commit to `main`. Branch from the latest `main`.
- Name the branch `<issue-number>-<short-slug>`, such as `42-export-button`. If your session
  was given a branch name, use that one and say so in the pull request.
- Commit in small steps with descriptive messages.

## Before pushing

1. Run `scripts/check.sh`.
2. If you changed models, migrations, queries or caching, run the tests on both setups. The
   commands are at the end of `docs/ci.md`.
3. If you changed the Dockerfile, the entrypoint or a Compose file, run
   `scripts/check.sh docker` where Docker is available.
4. For a larger change, ask the `pr-diff-reviewer` agent to review the branch.

If a check fails for a reason outside your change, name it in the pull request. Do not
invent a workaround.

## Open the pull request

- The title says what the change does.
- Fill in every section of `.github/pull_request_template.md`: the issue it closes, what
  changed, how to test it by hand, what you are unsure about and why each new dependency is
  needed.
- Tick each item of the checklist, or mark it N/A with a reason. `docs/definition-of-done.md`
  explains it.
- Say which acceptance criteria are not met, and why.
- The maintainer merges. Do not merge or enable auto-merge.
