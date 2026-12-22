# Dev container and Codespaces

The dev container gives you a workspace with PostgreSQL and Redis, the same services
as the project's defaults. It works in GitHub Codespaces, and in any editor that
supports dev containers, such as VS Code with Docker.

## Start

1. On GitHub, choose **Code → Codespaces → Create codespace**. In VS Code, open the
   project and run **Dev Containers: Reopen in Container**.
2. Wait for `dev_setup.sh` to finish. It installs the dependencies and git hooks,
   builds the front end, migrates the database and adds development data.
3. Start every development process:

   ```sh
   scripts/dev.sh
   ```

4. Open port 8000 from the **Ports** tab, and sign in as `admin` (password `admin`),
   or as `dev` (password `dev`), who is not staff.

Ctrl-C stops everything. In a codespace, keep port 8000 private: anyone who can open
it can sign in with these passwords.

`scripts/dev.sh` runs each line of `Procfile.dev`: the web server, and the watcher
that rebuilds the [front end](frontend.md) when a source or template changes. To add a process, such as a worker,
add a line there.

## What is in it

| Service | Image | Reached at |
| --- | --- | --- |
| `app` | `.devcontainer/Dockerfile`, as the user `vscode` | the editor's terminal |
| `postgres` | `postgres:18` | `postgres:5432`, database `app`, user and password `postgres` |
| `redis` | `redis:8` | `redis:6379` |

`.devcontainer/compose.yaml` sets `DATABASE_URL`, `REDIS_URL`, `ALLOWED_HOSTS` and
`CSRF_TRUSTED_ORIGINS` for the workspace. They win over the same names in `.env`, so
change them in the Compose file. Put other settings in `.env` as usual.

`vscode` can use `sudo` without a password, for example to install a package. To keep
a package after a rebuild, add it to the Dockerfile.

Terminals have short aliases, listed in `.devcontainer/bash_aliases.sh`. For example,
`dj` runs `manage.py`, `djt` runs the tests and `dev` runs `scripts/dev.sh`.

## Use SQLite, or go without Redis

Edit `.devcontainer/compose.yaml`, then rebuild the container with **Codespaces:
Rebuild Container** or **Dev Containers: Rebuild Container**. The two choices are
independent.

**SQLite instead of PostgreSQL:**

1. Set `DATABASE_URL: sqlite:///db.sqlite3` under `app`.
2. Delete the `postgres` entry under `depends_on`.
3. Delete the `postgres` service, and the `volumes` section at the end of the file.

**No Redis:**

1. Delete the `REDIS_URL` line under `app`. The cache is then a database table.
2. Delete the `redis` entry under `depends_on`.
3. Delete the `redis` service.

If you do both, delete the whole `depends_on` section, because it cannot be empty.
[Database and cache](database-and-cache.md) explains what each choice means.

## Reset the data

This deletes everything in the development database. Stop `scripts/dev.sh` first.

```sh
uv run python manage.py flush --noinput
./dev_setup.sh
```

To drop the tables too, for example after switching to a branch with different
migrations, run one of these instead of `flush`:

```sh
# PostgreSQL
uv run python manage.py dbshell -- -c 'DROP SCHEMA public CASCADE; CREATE SCHEMA public'
# SQLite
rm db.sqlite3
```

## Without the dev container

`dev_setup.sh` and `scripts/dev.sh` also work on your own machine with
[uv](https://docs.astral.sh/uv/) and the Node version in `.nvmrc`. Choose a database first: copy `.env.example` to
`.env` and edit `DATABASE_URL` and `REDIS_URL`.
