# Self-hosting

How to run the site on your own server, from the first start to upgrades. You need a
machine with [Docker](https://docs.docker.com/engine/install/) and Docker Compose 2.24.4 or
newer. A small virtual server or a computer at home is enough. You do not need to know
Python or Django.

For Railway, see [docker.md](docker.md#railway) instead.

## Start the site

1. **Get the files.** Replace the address with your repository's:

   ```sh
   git clone https://github.com/OWNER/REPOSITORY.git site
   cd site
   ```

2. **Create a file named `.env`** in that folder:

   ```sh
   # The address people type. See the next section
   APP_BASE_URL=http://localhost:8000
   # Choose your own, with letters and digits only
   POSTGRES_PASSWORD=
   ```

   Choose the password before the first start, because PostgreSQL reads it only when it
   creates the database.

3. **Choose where the image comes from.** If the project
   [publishes images](releasing.md), add these lines to `.env` to use one:

   ```sh
   COMPOSE_FILE=compose.yaml:compose.image.yaml
   APP_IMAGE=ghcr.io/OWNER/REPOSITORY:1.2.3
   ```

   Without them, the server builds the image itself. That takes a few minutes, and more
   memory than running the site.

4. **Start it:**

   ```sh
   docker compose up -d
   ```

   The first start creates the database and the secret keys. The site is ready when
   `docker compose ps` shows `web` as healthy.

5. **Create the administrator.** Print a link, and open it within 24 hours:

   ```sh
   docker compose exec web python manage.py create_setup_link
   ```

This runs the site with PostgreSQL and Redis. A small site can
[do without either](compose.md#without-postgresql-or-redis). Decide before you start,
because switching later does not move the data.

## Choose the address

`APP_BASE_URL` has to be exactly what people type, with `http` or `https` and any port.
After changing it, or anything else in `.env`, run `docker compose up -d` again.
[base-url.md](base-url.md) explains what follows from it.

### Your home network

Give the server a fixed address in your router, then use that address:

```sh
APP_BASE_URL=http://192.168.1.20:8000
```

Passwords cross the network unencrypted this way, so do it only on a network you trust.

### Tailscale

[Tailscale Serve](https://tailscale.com/docs/features/tailscale-serve) gives the site an
HTTPS address that only people in your tailnet can open:

```sh
tailscale serve --bg 8000
```

Put the address it prints in `.env`:

```sh
APP_BASE_URL=https://NAME.TAILNET.ts.net
CLIENT_IP_HEADER=X-Forwarded-For
HTTP_PORT=127.0.0.1:8000
```

### The internet

Point your domain at the server, and put a proxy that handles HTTPS in front of the site:

```sh
APP_BASE_URL=https://www.example.com
CLIENT_IP_HEADER=X-Forwarded-For
HTTP_PORT=127.0.0.1:8000
```

The `127.0.0.1` in `HTTP_PORT` matters. It lets only programs on the server reach the site
directly, so nobody can go around the proxy.

With [Caddy](https://caddyserver.com/), this is the whole `Caddyfile`. Caddy gets the
certificate itself:

```text
www.example.com {
    reverse_proxy 127.0.0.1:8000
}
```

nginx needs [three more headers](base-url.md#behind-a-proxy). If the proxy runs in a
container of its own, it cannot reach `127.0.0.1` on the server. Put it on the same Docker
network, and send requests to `web:8000`.

Once HTTPS works, consider the [HTTPS options](security.md#https-options).

## Let people in

People need an invite to join. Create a link in the admin, under **Invites**, and send it
to them. To let anyone join, or nobody, change `REGISTRATION_MODE` in the admin under
**Core → Runtime settings**. [accounts.md](accounts.md#who-can-join) has the details.

The site's name is there too, as `SITE_NAME`.

Someone who forgets their password needs
[a reset link from you](accounts.md#forgotten-passwords), unless you set up a mail server.

## Back up

Backups are off until you turn them on. Add these to `.env`, with a folder on another
disk:

```sh
COMPOSE_PROFILES=backup
BACKUP_PATH=/srv/backups
```

Then run `docker compose up -d`. It makes a backup now and one every day, and keeps the
newest seven. This works with PostgreSQL only. [backup.md](backup.md) covers SQLite, and
how to restore.

## Upgrade

Follow [UPGRADING.md](../UPGRADING.md). It says what to do first for each version.

## When something is wrong

Start with the log:

```sh
docker compose logs --tail 50 web
```

| Problem | Likely cause |
| --- | --- |
| `web` keeps restarting | the last line of the log says what to fix |
| "Bad Request" on every page | the address in the browser is not the one in `APP_BASE_URL`. Add other names to [`EXTRA_ALLOWED_HOSTS`](base-url.md) |
| logging in fails with a CSRF error | `APP_BASE_URL` says `http` but people use `https`, or the other way round |
| "password authentication failed" in the log | `POSTGRES_PASSWORD` changed after the first start. See [compose.md](compose.md#start-it) |
| everyone is locked out after failed sign-ins | `CLIENT_IP_HEADER` is not set [behind a proxy](accounts.md#the-visitors-address-behind-a-proxy) |
| something else | open `/readyz`, which [names what is not working](health.md) |
