FROM ghcr.io/astral-sh/uv:python3.14-trixie

# postgresql-client provides psql, which `manage.py dbshell` runs. Node needs libatomic1.
RUN apt-get update && apt-get install -y --no-install-recommends \
    gettext \
    git \
    libatomic1 \
    locales \
    postgresql-client \
    sudo \
    vim \
    && echo "en_US.UTF-8 UTF-8" > /etc/locale.gen \
    && locale-gen \
    && rm -rf /var/lib/apt/lists/*

# Node builds the front end. Keep the major version the same as .nvmrc.
COPY --from=node:26-trixie-slim /usr/local/bin/node /usr/local/bin/node
COPY --from=node:26-trixie-slim /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
    && ln -s ../lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx

ENV LANG=en_US.UTF-8 \
    LANGUAGE=en_US:en

COPY bash_aliases.sh /tmp/bash_aliases.sh
RUN tail -n +2 /tmp/bash_aliases.sh >> /etc/bash.bashrc && rm /tmp/bash_aliases.sh

# The user that everything in the container runs as. The password-free sudo is for
# installing packages while developing.
RUN useradd --create-home --uid 1000 --shell /bin/bash vscode \
    && echo "vscode ALL=(ALL) NOPASSWD:ALL" > /etc/sudoers.d/vscode \
    && chmod 0440 /etc/sudoers.d/vscode

# The virtual environment is in the home folder, not the checkout, so it never
# mixes with one made outside the container. It also stays writable when the dev
# container tools change the user's ID to match the host's, because they give the
# user its home folder again.
ENV UV_PROJECT_ENVIRONMENT=/home/vscode/venv \
    PATH="/home/vscode/venv/bin:$PATH"

USER vscode
WORKDIR /workspace
