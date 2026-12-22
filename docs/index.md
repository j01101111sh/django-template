# Documentation

Start with the page that fits what you want to do.

| I want to | Page |
| --- | --- |
| start a project from this template | [Starting a new project](new-project.md) |
| run a site on my own server | [Self-hosting](self-hosting.md) |
| work on the code | [Dev container and Codespaces](codespaces.md) |
| look up a setting | [Configuration reference](configuration.md) |
| know why it is built this way | [Decision records](adr/README.md) |

```{toctree}
:caption: Start
:hidden:

new-project
self-hosting
```

```{toctree}
:caption: Run a site
:hidden:

compose
docker
base-url
accounts
notifications
backup
configuration
runtime-settings
database-and-cache
security
health
operations-dashboard
logging
error-reporting
```

```{toctree}
:caption: Work on the code
:hidden:

codespaces
frontend
csp
testing
e2e
ci
definition-of-done
releasing
docs-site
claude-code
```

```{toctree}
:caption: Decisions
:glob:
:hidden:

adr/README
Template for a record <adr/0000-template>
adr/*
```
