"""Local session cache helpers."""
from __future__ import annotations

from dataclasses import asdict, dataclass
import json
import os
from pathlib import Path
import secrets

from .region import DEFAULT_REGION, validate_region

CONFIG_DIR = Path(os.environ.get("TAPO_CARE_BACKUP_CONFIG_DIR", Path.home() / ".config" / "tapo-care-backup"))
DEFAULT_CONFIG_PATH = CONFIG_DIR / "session.json"


class SessionCacheError(ValueError):
    """Raised when a saved session cache file is malformed or invalid."""


@dataclass(frozen=True)
class StoredSession:
    token: str
    email: str
    region: str
    app_server_url: str | None = None


def save_session(session: StoredSession, path: Path = DEFAULT_CONFIG_PATH) -> None:
    """Persist a session token atomically with owner-only permissions from creation."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(asdict(session), indent=2, sort_keys=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.{secrets.token_hex(6)}.tmp")
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    fd = os.open(tmp, flags, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            fd = -1
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
    except Exception:
        if fd != -1:
            os.close(fd)
        tmp.unlink(missing_ok=True)
        raise
    os.chmod(path, 0o600)


def load_session(path: Path = DEFAULT_CONFIG_PATH) -> StoredSession:
    """Load a cached session token."""
    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise SessionCacheError("Invalid session cache: malformed JSON") from exc
    if not isinstance(data, dict):
        raise SessionCacheError("Invalid session cache: expected a JSON object")
    token = data.get("token")
    if not isinstance(token, str) or not token.strip():
        raise SessionCacheError("Invalid session cache: missing non-empty token")
    raw_region = data.get("region", DEFAULT_REGION)
    if raw_region is None:
        region = DEFAULT_REGION
    else:
        try:
            region = validate_region(raw_region)
        except ValueError as exc:
            raise SessionCacheError("Invalid session cache: invalid region") from exc
    return StoredSession(
        token=token,
        email=data.get("email", ""),
        region=region,
        app_server_url=data.get("app_server_url"),
    )
