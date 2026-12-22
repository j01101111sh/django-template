# Claude Code

The repository holds a shared setup for [Claude Code](https://code.claude.com/docs), so
every session starts with the project's conventions.

| File | Purpose |
| --- | --- |
| `CLAUDE.md` | layout, commands and conventions; read in every session |
| `.claude/rules/` | rules for CI, the front end, migrations and tests; read when Claude opens a file that matches the `paths` at the top |
| `.claude/agents/codebase-explorer.md` | searches the code without filling the conversation |
| `.claude/agents/pr-diff-reviewer.md` | reviews a branch before its pull request |
| `.claude/agents/test-triage.md` | runs failing checks and reports the causes |
| `.claude/skills/pr-workflow/` | the steps from issue to pull request; also `/pr-workflow` |
| `.claude/settings.json` | runs `scripts/cloud_session_start.sh` when a session starts |

Keep `CLAUDE.md` short, because every session reads all of it. Put details in `docs/` and
rules for one kind of file in `.claude/rules/`. Personal settings go in
`.claude/settings.local.json`, which git ignores.

## Cloud sessions

`scripts/cloud_session_start.sh` prepares a
[cloud session](https://code.claude.com/docs/en/claude-code-on-the-web), so that
`scripts/check.sh` works from the start. It does nothing on your own machine.

1. Copies `.env.example` to `.env` if there is no `.env`.
2. Starts PostgreSQL and Redis if `DATABASE_URL` and `REDIS_URL` point at `localhost`, and
   creates the database and its user.
3. Installs the Python in `.python-version` if only a beta of it is there, then the Python
   and front end packages.

It does not migrate the database, build the front end or install the git hooks. Run
`./dev_setup.sh` for those before starting the site.

To use SQLite or skip Redis in cloud sessions, change `DATABASE_URL` and `REDIS_URL` in
`.env.example`, or set them in the cloud environment, which wins.

A step that fails is reported to Claude, and the session still starts.

## In a new project

Change the first lines of `CLAUDE.md` to describe your project, and keep its list of apps
up to date. If you settle on one database, remove the lines about supporting both from
`CLAUDE.md`, `.claude/rules/` and the agents.
