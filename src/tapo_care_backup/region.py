"""Region helpers for TP-Link/Tapo NBU endpoints."""
from __future__ import annotations

import re
from urllib.parse import urlsplit

DEFAULT_REGION = "aps1"

_VALID_REGION_RE = re.compile(r"^[a-z]+[0-9]+$")
_HOST_REGION_RE = re.compile(r"^([a-z]+[0-9]+)-app-(?:server|cloudgateway)\.")


def validate_region(region: str) -> str:
    """Validate and normalize a TP-Link region code (e.g. `aps1`, `euw1`, `use1`)."""
    if not isinstance(region, str):
        raise ValueError("Invalid Tapo region: expected a region code such as aps1, euw1, or use1")
    normalized = region.strip().lower()
    if not _VALID_REGION_RE.fullmatch(normalized):
        raise ValueError("Invalid Tapo region: expected a region code such as aps1, euw1, or use1")
    return normalized


def region_from_app_server_url(app_server_url: str | None, default: str = DEFAULT_REGION) -> str:
    """Extract `aps1`/`euw1`/`use1` from a TP-Link app server URL.

    Japan and nearby APAC accounts usually resolve to `aps1`. We default there
    because it is the most useful fallback for this repository's owner.
    """
    fallback = validate_region(default)
    if not app_server_url or not isinstance(app_server_url, str):
        return fallback
    try:
        parsed = urlsplit(app_server_url.strip())
    except ValueError:
        return fallback
    if parsed.scheme.lower() not in {"http", "https"} or not parsed.hostname:
        return fallback
    match = _HOST_REGION_RE.match(parsed.hostname.lower())
    return match.group(1) if match else fallback


def care_base_url(region: str | None = None) -> str:
    """Return the regional Tapo Care app API base URL."""
    resolved = DEFAULT_REGION if region is None else validate_region(region)
    return f"https://{resolved}-app-tapo-care.i.tplinknbu.com"


def app_server_url_for_region(region: str | None = None) -> str:
    """Return a best-effort regional app server URL for account/device APIs."""
    resolved = DEFAULT_REGION if region is None else validate_region(region)
    return f"https://{resolved}-app-server.iot.i.tplinknbu.com"
