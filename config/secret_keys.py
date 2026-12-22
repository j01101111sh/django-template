"""Generate missing secret keys once, and keep them in the data directory.

The container entrypoint calls ``ensure_secret_keys``, which generates and saves.
The settings call ``load_saved_keys``, which only reads, so that a command run beside
the entrypoint (``docker exec``) uses the same keys.

An environment variable always wins: its file is then neither read nor written.
"""

import contextlib
import logging
import os
import secrets
from collections.abc import Callable, Mapping, MutableMapping
from dataclasses import dataclass
from pathlib import Path

from cryptography.fernet import Fernet
from django.core.exceptions import ImproperlyConfigured

from config.env import Env

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR_DESCRIPTION = (
    "Directory for generated secret keys and a SQLite database. When empty, the "
    "project folder. The Docker image sets it to /data."
)

KEY_FILE_MODE = 0o600


def generate_secret_key() -> str:
    """Return a new Django ``SECRET_KEY``."""
    return secrets.token_urlsafe(50)


def generate_field_encryption_key() -> str:
    """Return a new Fernet key."""
    return Fernet.generate_key().decode("ascii")


@dataclass(frozen=True, slots=True, kw_only=True)
class SavedKey:
    """A secret that is kept in a file when its environment variable is unset."""

    env_name: str
    file_name: str
    generate: Callable[[], str]
    # Losing this key makes stored data unreadable, so it is never generated where
    # it would disappear with the container.
    needs_volume: bool = False


SAVED_KEYS: tuple[SavedKey, ...] = (
    SavedKey(
        env_name="SECRET_KEY",
        file_name="secret_key",
        generate=generate_secret_key,
    ),
    SavedKey(
        env_name="FIELD_ENCRYPTION_KEY",
        file_name="field_encryption_key",
        generate=generate_field_encryption_key,
        needs_volume=True,
    ),
)


def _data_dir(environ: Mapping[str, str]) -> Path:
    """Return the data directory, resolved as the settings resolve it."""
    # A private reader, because the settings register DATA_DIR on the shared one.
    return BASE_DIR / Env(environ).get_str(
        "DATA_DIR",
        default="",
        description=DATA_DIR_DESCRIPTION,
    )


def _is_set(environ: Mapping[str, str], name: str) -> bool:
    """Return whether ``name`` has a value. A blank one counts as unset."""
    return Env(environ).raw(name) is not None


def is_on_volume(directory: Path) -> bool:
    """Return whether ``directory`` is on another filesystem than ``/``.

    In a container that means a mounted volume, which outlives the container.
    """
    return directory.stat().st_dev != Path("/").stat().st_dev


def _reason(error: Exception) -> str:
    """Return why ``error`` happened, without any file contents."""
    if isinstance(error, OSError) and error.strerror is not None:
        return error.strerror
    return type(error).__name__


def read_key_file(path: Path) -> str | None:
    """Return the key saved at ``path``, or ``None`` if there is no such file.

    Raises:
        ImproperlyConfigured: If the file cannot be read or is empty. An empty file
            is never replaced silently: a new encryption key would make every
            encrypted value unreadable.
    """
    try:
        value = path.read_text(encoding="ascii").strip()
    except FileNotFoundError:
        return None
    except (OSError, UnicodeDecodeError) as error:
        raise ImproperlyConfigured(
            f"Cannot read the key file {path}: {_reason(error)}.",
        ) from None
    if not value:
        raise ImproperlyConfigured(
            f"The key file {path} is empty. Restore it from a backup, or delete it to "
            "generate a new key. See docs/docker.md first.",
        )
    return value


def write_key_file(path: Path, value: str) -> str:
    """Save ``value`` at ``path`` unless a key is there already; return the saved key.

    The key is written to a temporary file and then hard-linked into place. Linking
    fails when ``path`` exists, so containers that start together all end up with the
    first one's key, and none reads a half-written file.

    Raises:
        ImproperlyConfigured: If the key cannot be saved.
    """
    temporary = path.with_name(f".{path.name}.{secrets.token_hex(8)}.tmp")
    try:
        descriptor = os.open(
            temporary,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL,
            KEY_FILE_MODE,
        )
        with os.fdopen(descriptor, "w", encoding="ascii") as file:
            file.write(f"{value}\n")
            file.flush()
            os.fsync(file.fileno())
        try:
            os.link(temporary, path)
        except FileExistsError:
            return read_key_file(path) or value
    except OSError as error:
        raise _cannot_save(path.parent, error) from None
    finally:
        with contextlib.suppress(OSError):
            temporary.unlink()
    return value


def _cannot_save(directory: Path, error: OSError) -> ImproperlyConfigured:
    """Return the error for a data directory that cannot be written."""
    return ImproperlyConfigured(
        f"Cannot save generated keys in {directory}: {_reason(error)}. Mount a volume "
        "there that this user can write, or set SECRET_KEY and FIELD_ENCRYPTION_KEY.",
    )


def ensure_secret_keys(environ: MutableMapping[str, str] | None = None) -> None:
    """Put every key in ``environ``, generating and saving those that are missing.

    Args:
        environ: The environment to read and update; ``os.environ`` by default.

    Raises:
        ImproperlyConfigured: If a key file is unusable or cannot be written.
    """
    target = os.environ if environ is None else environ
    directory = _data_dir(target)
    load_saved_keys(directory, target)
    missing = [key for key in SAVED_KEYS if not _is_set(target, key.env_name)]
    if not missing:
        return
    try:
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        on_volume = is_on_volume(directory)
    except OSError as error:
        raise _cannot_save(directory, error) from None
    # Logged as warnings: logging is not configured yet, so nothing lower is shown.
    for key in missing:
        if key.needs_volume and not on_volume:
            logger.warning(
                "%s is not set, and was not generated because %s is not on a volume. "
                "Secret runtime settings cannot be saved. See docs/docker.md.",
                key.env_name,
                directory,
            )
            continue
        path = directory / key.file_name
        target[key.env_name] = write_key_file(path, key.generate())
        logger.warning(
            "Generated %s and saved it to %s. %s",
            key.env_name,
            path,
            "Back it up."
            if on_volume
            else "It is lost with this container, because no volume is mounted there.",
        )


def load_saved_keys(
    directory: Path,
    environ: MutableMapping[str, str] | None = None,
) -> None:
    """Put saved keys in ``environ`` where the variable is unset. Generates nothing.

    Args:
        directory: The data directory.
        environ: The environment to read and update; ``os.environ`` by default.

    Raises:
        ImproperlyConfigured: If a key file exists but is unusable.
    """
    target = os.environ if environ is None else environ
    for key in SAVED_KEYS:
        if _is_set(target, key.env_name):
            continue
        value = read_key_file(directory / key.file_name)
        if value is not None:
            target[key.env_name] = value
