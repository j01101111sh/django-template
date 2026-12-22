# Upgrading

How to move a running site to a newer version. The footer of every page shows the version
and commit you run now.

## Steps

1. Read the [notes](#notes-by-version) for every version after yours.
2. [Back up](docs/backup.md). The new version changes the database when it starts, and
   an older version may not work with the result.
3. Update, in the way you run the site:

   - **Docker Compose with a [published image](docs/compose.md#run-a-published-image):**
     set the new version in `APP_IMAGE` in `.env`, then

     ```sh
     git pull
     docker compose pull
     docker compose up -d
     ```

   - **Docker Compose with an image built on the server:**

     ```sh
     git pull
     docker compose up -d --build
     ```

   - **Railway:** deploy the new commit.

4. Check that the footer shows the new version. If the site does not start, the last line
   of `docker compose logs web` says why.

## Going back

Start the old version on the backup you made in step 2. With Docker Compose, set the old
version in `APP_IMAGE`, or check out the old commit, and
[restore](docs/backup.md#restore).

## Notes by version

### Unreleased

For a site that runs a version of the template from before December 2026:

- **Set `APP_BASE_URL`** to the site's address. The app does not start without it. It
  replaces `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS`. See
  [base-url.md](docs/base-url.md).
- **Set `CLIENT_IP_HEADER`** if the site is behind a proxy, `X-Real-IP` on Railway. See
  [accounts.md](docs/accounts.md).
- **Set `REGISTRATION_MODE=open`** to keep sign-up open to anyone. Otherwise people need an
  invite. See [accounts.md](docs/accounts.md#who-can-join).
- **Rename the user tables** if the database has a `users_customuser` table. `migrate`
  stops until you do. The SQL is in
  [pull request 104](https://github.com/j01101111sh/django-template/pull/104).
- **With SQLite in Docker,** mount a volume at `/data`. See
  [docker.md](docs/docker.md#the-data-volume).
- **Without Redis,** the cache moves to a new table, `database_cache`. `migrate` creates
  it, and a Docker container runs that when it starts. The cache starts empty, which also
  ends sign-in lockouts. Once every process runs the new version, delete the old table:
  `DROP TABLE my_cache_table;`
- Everyone is logged out once.
