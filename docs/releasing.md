# Releasing

`.github/workflows/publish.yml` publishes the [Docker image](docker.md) to the GitHub
Container Registry as `ghcr.io/OWNER/REPOSITORY`. The name comes from the repository, so
a project made from this template has nothing to set up.

## Tags

| Tag | Published by | Moves |
| --- | --- | --- |
| `edge` | every push to `main` | with each push |
| `1.2.3` | the Git tag `v1.2.3` | never |
| `1.2`, `1` | the same | to the newest patch or minor release; there is no bare `0` |
| `latest` | the same | to the newest release |
| `1.3.0-rc.1` | the Git tag `v1.3.0-rc.1` | never; a pre-release moves no other tag |
| `sha-0ff8ff8` | all of the above | never |

Use a full version in production.

Every image is built for amd64 and arm64, each on its own kind of machine. It is pushed
without a tag, and `scripts/smoke_test_image.sh` starts it on SQLite, and on PostgreSQL
with Redis. Only when both platforms pass does the image get its tags. If one fails, the
tags stay on the image they had.

## Choosing a version

Versions follow [Semantic Versioning](https://semver.org/). For someone who runs the app:

- **patch**, 1.2.3 to 1.2.4: fixes only.
- **minor**, 1.2.3 to 1.3.0: new features. Nothing to do before upgrading.
- **major**, 1.2.3 to 2.0.0: something to do first, such as setting a new variable.

Before 1.0.0, a minor release may need action too.

## Make a release

1. Check that CI and the latest **Publish image** run on `main` passed.
2. Open a pull request that names the version in two files:
   - in `CHANGELOG.md`, rename `Unreleased` to the version and date, and add a new empty
     `Unreleased` above it;
   - in `UPGRADING.md`, do the same if there are notes under `Unreleased`.
3. Merge it, then tag the merge commit:

   ```sh
   git switch main
   git pull
   git tag -a v1.2.3 -m v1.2.3
   git push origin v1.2.3
   ```

4. Wait for the **Publish image** run of the tag. Its summary lists the published tags.
5. On GitHub, create a release from the tag, with the changelog section as its text.

The Git tag is the only place that sets the version. `version` in `pyproject.toml` is not
used.

Never move or reuse a version tag. To fix a bad release, make a new one.

## After the first run

The first push to `main` creates the package. GitHub makes new packages private. To let
anyone pull the image, open the package's page, then **Package settings** and **Change
visibility**. A public package cannot be made private again.

## Starting a project from this template

[new-project.md](new-project.md) lists everything to change. For releases, empty the
`Unreleased` sections of `CHANGELOG.md` and `UPGRADING.md`. They describe the template, not
your project.
