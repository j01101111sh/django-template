# 0003. Run tasks from the database, with an in-house scheduler

- Status: Superseded by [0006](0006-no-task-worker-or-scheduler.md)
- Date: 2026-12-22
- Issue: #97, built in #90
- Deciders: `j01101111sh`

## Context

Django's [Tasks framework](https://docs.djangoproject.com/en/6.1/ref/tasks/)
defines and enqueues tasks, but Django ships no backend for production, no worker
and no recurring schedules. The template needs all three.

Constraints:

- PostgreSQL and Redis are defaults, not requirements (#76). A project may use
  SQLite or leave Redis out, and tasks must still work.
- A task should be saved in the same transaction as the data it works on, so a
  rollback cannot leave a task behind and a commit cannot lose one.
- One image runs the `web`, `worker` and `scheduler` roles. Fewer services are
  easier to host.

## Options considered

### django-tasks-db

[django-tasks-db](https://pypi.org/project/django-tasks-db/) stores tasks as
database rows, and its `db_worker` command runs them.

- Pro: needs no service beyond the database, and supports PostgreSQL and SQLite.
- Pro: enqueueing is part of the caller's transaction.
- Pro: delayed tasks survive restarts, and results can be read in the admin.
- Con: beta, with a small maintainer base.
- Con: it does not retry failed tasks, or recover a task whose worker was killed.
- Con: workers poll the database.

### django-tasks-rq

[django-tasks-rq](https://pypi.org/project/django-tasks-rq/) runs tasks through
RQ.

- Pro: RQ is mature, and workers do not poll the database.
- Con: Redis becomes a requirement, and has to be persisted and backed up because
  it holds the queue.
- Con: enqueueing is not part of the database transaction.

### Celery

- Pro: the most widely used, with retries and schedules built in.
- Con: needs a message broker, and tasks use its own API instead of Django's.

### Recurring jobs

- **Host cron:** schedules live outside the code and its tests, and every host
  has to be set up.
- **A scheduling package:** another young dependency for a small amount of code.
- **An in-house command:** a loop that reads schedules declared in code and
  enqueues what is due. It can claim a job, enqueue it and set its next run in
  one transaction.

## Decision

Use django-tasks-db, run by `manage.py db_worker` in the `worker` role. Write a
small scheduler command for the `scheduler` role, which keeps its state in the
database. Redis is never needed to run tasks.

## Consequences

- Application code uses only the `django.tasks` API, so a project can change the
  backend in settings. Only maintenance code may import `django_tasks_db`.
- Pin django-tasks-db to a minor version while it is beta.
- Tasks must be safe to run twice. One that needs retries enqueues itself again
  with a later `run_after`, up to a limit.
- A task whose worker is killed stays `RUNNING`. A scheduled job marks such tasks
  as failed after a timeout.
- After an outage the scheduler enqueues a missed job once, not once per missed
  run.
- Old results are pruned on a schedule.
- The scheduler must stay correct if two copies run at once. On PostgreSQL it
  locks due rows with `SELECT ... FOR UPDATE SKIP LOCKED`. SQLite has no row
  locks and Django ignores that option there, so the scheduler needs an exclusive
  transaction, as `db_worker` uses.
- SQLite allows one writer at a time, and every role must be on the same machine
  and share the database file. Use PostgreSQL for frequent tasks or several
  workers.
- Reconsider this if Django gains its own production backend or schedules.

## Validation

- **SQLite:** a throwaway project on Django 6.1.4 and django-tasks-db 0.13.0 ran
  40 tasks through two `db_worker` processes started together. Each task ran
  exactly once, a task due in an hour stayed queued, and a task enqueued in a
  rolled-back transaction left no row.
- **PostgreSQL:** cfb-poll-share runs this design. Its
  [ADR 0003](https://github.com/j01101111sh/cfb-poll-share/blob/main/docs/adr/0003-task-backend-and-scheduler.md)
  records the prototype, including the killed worker and two schedulers running
  at once.

The scheduler has not been tried on SQLite. #90 has to test it there.
