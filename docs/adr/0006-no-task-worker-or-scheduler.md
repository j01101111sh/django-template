# 0006. Do without a task worker and scheduler

- Status: Accepted
- Date: 2026-12-22
- Issue: #90, closed as not planned
- Deciders: `j01101111sh`
- Supersedes: [0003](0003-task-backend-and-scheduler.md)

## Context

Record 0003 chose django-tasks-db and an in-house scheduler. #90 was to build them, but
was canceled before any code was written. Later work still needs a rule for jobs that
would have gone to a worker.

The template has little such work: it sends password reset mail and clears out old rows.
The features still planned, the operations dashboard (#94) and in-app notifications
(#95), have been revised to need neither a worker nor a scheduler.

## Options considered

### Keep the design in 0003

- Pro: slow work leaves the request, and jobs can be delayed or run on a schedule.
- Con: every project hosts and monitors two more processes, even if it has no tasks.
- Con: it depends on a beta package, and on a scheduler that the template has to maintain.

### Do the work in the web process

- Pro: a site needs only the web process and its database, plus Redis if it uses it.
- Pro: nothing can stop unnoticed while the site still looks healthy.
- Con: slow work makes a visitor wait, and nothing retries work that fails.
- Con: nothing happens at a set time, or while the site has no visitors.

## Decision

The template has no task queue, worker or scheduler. Work is done by the request that
causes it. A project that needs background tasks adds them itself.

## Consequences

- Do not enqueue tasks with `django.tasks`. Without a configured backend, Django runs a
  task immediately, inside the request, so it only looks like background work.
- Save rows that belong to a change, such as notifications, in the same transaction as
  the change.
- Call another service, such as a mail server, only after the transaction commits. Set a
  timeout, and do not let a failure break the request. Log or record the failure, because
  nothing retries it.
- Check expiry when a row is read, so that an expired row that is still there does no harm.
- Delete old rows when new ones are added, or document a command that does it.
- A management command may do upkeep that a host runs from its own cron, but no feature may
  depend on it being run.
- Leave out features that must run at a set time or take longer than a request can.
- A project that adds background tasks should supersede this record. Record 0003 is a
  starting point: its comparison and its SQLite test still apply, but its scheduler was
  never tried on SQLite. The worker is a new role in `config/entrypoint.py`, and needs the
  image's health check turned off (see [health.md](../health.md)).

## Validation

`main` has no task backend, worker or scheduler: `config/entrypoint.py` has only the `web`
and `runserver` roles. Existing features already work this way:

- `accounts/services/reset_email.py` sends mail in the request, and logs a failure without
  showing an error.
- `accounts/services/first_admin.py` checks expiry when a setup link is used, and deletes
  earlier links when it creates one.
