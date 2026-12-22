# Architecture decision records

Each record states one decision that later work must follow, and why it was
made. Read the relevant record before working in its area.

## Writing a record

1. Copy [`0000-template.md`](0000-template.md) to `NNNN-short-slug.md`, using the
   next free number.
2. Fill it in. Merging the pull request accepts the decision, so set the status
   to `Accepted`. Use `Proposed` only to merge a record before deciding.
3. Add a row to the index below in the same pull request.

A record is not edited after it is accepted, apart from its status. To change a
decision, write a new record, mark the old one `Superseded by NNNN` and update
both rows in the index.

## Starting a project from this template

These records explain the template's choices, so keep the ones your project
still follows and continue the numbering. Their issue numbers refer to
[django-template](https://github.com/j01101111sh/django-template/issues). If your
project chooses differently, supersede the record instead of deleting it.

## Index

"Built in" is the issue that puts the decision into the code.

| Record | Title | Status | Built in |
| --- | --- | --- | --- |
| [0001](0001-frontend-build-with-vite.md) | Build the front end with Vite | Accepted | #85 |
| [0002](0002-static-checks-with-ruff-and-ty.md) | Static checks with ruff, strict ty and django-types | Accepted | #78, #103 |
| [0003](0003-task-backend-and-scheduler.md) | Run tasks from the database, with an in-house scheduler | Superseded by [0006](0006-no-task-worker-or-scheduler.md) | Never built |
| [0004](0004-partial-updates-with-htmx.md) | Partial page updates with htmx 4 | Accepted | #85 |
| [0005](0005-configurable-database-and-cache.md) | Support SQLite and running without Redis | Accepted | #76 |
| [0006](0006-no-task-worker-or-scheduler.md) | Do without a task worker and scheduler | Accepted | Nothing to build |
