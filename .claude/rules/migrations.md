---
paths:
  - "**/migrations/**"
  - "**/models/**"
---

# Migrations

- Migrations must run on both PostgreSQL and SQLite. Avoid `django.contrib.postgres` and
  raw SQL for one database.
- Never edit or delete a migration that is on `main`. Add a new one.
- Generate schema changes with `makemigrations` and give the file a descriptive name. Write
  a data migration by hand only when data has to change, and make it reversible.
- An app must have one last migration. Before adding one, look for the same number in other
  open pull requests. The one that merges second renumbers its own.
- Verify with `scripts/check.sh migrations`. After changing a migration, run the tests
  once with `--create-db`, because test databases are reused.
- A new model needs a factory in its app's `tests/factories/`.
