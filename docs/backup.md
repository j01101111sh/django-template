# Backup and restore

A backup needs two things that belong together: the database, and `/data`, the volume
with the generated secret keys. Without `field_encryption_key`, the saved
[secret settings](runtime-settings.md#secret-settings) cannot be read. Redis is only a
cache and is not backed up.

These steps are for the stack in [compose.md](compose.md). With SQLite, go to
[SQLite](#sqlite).

## PostgreSQL

The optional `backup` profile makes a backup now, and then one every day:

```sh
docker compose --profile backup up -d
```

To have it start with a plain `docker compose up -d`, put `COMPOSE_PROFILES=backup` in
`.env`. These can go there too:

| Variable | Default | Meaning |
| --- | --- | --- |
| `BACKUP_KEEP` | `7` | how many backups to keep; older ones are deleted |
| `BACKUP_INTERVAL` | `86400` | seconds between backups |
| `BACKUP_PATH` | `backups` | where they go: a volume name, or an absolute path on this machine |

Set `BACKUP_PATH` to a folder on another disk or a network share. A backup on the same
disk is lost with it. The backups contain the secret keys, so only root can read them, and
a copy elsewhere needs the same care.

To list the backups, or make one now:

```sh
docker compose --profile backup run --rm backup list
docker compose --profile backup run --rm backup once
```

A failed backup leaves nothing behind and the next one runs as planned. Look for
`error` in `docker compose --profile backup logs backup`.

### Restore

This replaces the whole database and everything in `/data`. It works the same on a new
server: install Docker, check out the version of the project that made the backup, and
set `BACKUP_PATH` to the folder with the backups.

1. Stop everything that writes:

   ```sh
   docker compose --profile backup stop web backup
   ```

2. Restore the newest backup, or add a name from `list` at the end for another one:

   ```sh
   docker compose --profile backup run --rm backup restore
   ```

3. Start again:

   ```sh
   docker compose --profile backup up -d
   ```

Both files of the backup are read to the end before anything is replaced. If the
database part fails, the database stays as it was.

## SQLite

The database is a file in `/data`, so one archive of `/data` holds everything. Stop the
app first, so that nothing changes while the file is copied:

```sh
docker compose stop web
docker compose run --rm -T --entrypoint tar web -C /data -cz . > backup.tar.gz
docker compose start web
```

To restore it, on this server or a new one:

```sh
docker compose stop web
docker compose run --rm -T --entrypoint sh web \
  -c 'find /data -mindepth 1 -delete && tar -C /data -xz' < backup.tar.gz
docker compose up -d
```

To copy only the database while the site stays up, let SQLite write the copy. Copying
the file itself can catch it half-written:

```sh
docker compose exec web python -m sqlite3 /data/db.sqlite3 "VACUUM INTO '/data/copy.sqlite3'"
docker compose cp web:/data/copy.sqlite3 .
docker compose exec web rm /data/copy.sqlite3
```

## Check that it works

```sh
scripts/check_backup.sh
```

CI runs this on every pull request. It backs up a throwaway PostgreSQL stack, deletes the
stack with its volumes, restores into a new one and compares the rows and keys. It also
checks that damaged and missing backups change nothing. Try a restore of your own backups
now and then as well.
