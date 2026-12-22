"""
Loopback-Safe Pixel Office Roster Sync Helper (`ai_office.pixel_sync`)
======================================================================
Shared by both FastAPI (`ai_office.webapp.server`) and CLI (`ai_office.cli`) to push
best-effort, non-blocking `/api/internal/roster-sync` snapshots to Fastify `:3100`.
Enforces strict loopback host validation, no HTTP proxy, and no 3xx redirects.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from .nhieu_cong_ty import dia_chi_web

_LOOPBACK_HOSTS: frozenset[str] = frozenset({"127.0.0.1", "localhost", "::1"})
DEFAULT_PIXEL_ROSTER_SYNC_URL = "http://127.0.0.1:3100"
DEFAULT_ROSTER_SYNC_TIMEOUT = 0.4
CLI_ROSTER_SYNC_TIMEOUT = 1.5


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Refuse all HTTP 3xx redirects so SSRF cannot pivot off loopback responses."""

    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: Any,
        code: int,
        msg: str,
        headers: Any,
        newurl: str,
    ) -> urllib.request.Request | None:
        if fp is not None:
            try:
                fp.close()
            except Exception:  # noqa: BLE001
                pass
        raise urllib.error.URLError(f"Redirects disabled (HTTP {code})")


_NO_PROXY_OPENER = urllib.request.build_opener(
    urllib.request.ProxyHandler({}),
    _NoRedirectHandler(),
)


def push_roster_sync(
    roster_preset: str,
    roster: list[dict[str, Any]],
    *,
    action: str = "sync",
    slug: str | None = None,
    pixel_url: str | None = None,
    timeout: float = DEFAULT_ROSTER_SYNC_TIMEOUT,
    root: Path | str | None = None,
) -> bool:
    """
    Best-effort, non-blocking loopback HTTP POST to `<pixel_url>/api/internal/roster-sync`.
    Mirrors the SSRF-safe, proxy-bypass, no-redirect pattern of `office_hook._push_choreography`.
    """
    if os.environ.get("AI_OFFICE_DISABLE_HTTP_PUSH") == "1":
        return False

    raw_url = pixel_url.strip() if pixel_url is not None else dia_chi_web(root)  # web của công ty ở `root`

    if not raw_url:
        return False

    try:
        parsed = urllib.parse.urlsplit(raw_url)
        scheme = parsed.scheme.lower()
        if scheme not in ("http", "https"):
            return False
        if parsed.username is not None or parsed.password is not None:
            return False
        if parsed.query or parsed.fragment:
            return False
        host = (parsed.hostname or "").strip().lower()
        if host not in _LOOPBACK_HOSTS:
            return False
        if parsed.path.rstrip("/") not in ("", "/api/internal/roster-sync"):
            return False
        port = parsed.port
    except ValueError:
        return False

    effective_host = "127.0.0.1" if host == "localhost" else (f"[{host}]" if ":" in host else host)
    netloc = f"{effective_host}:{port}" if port is not None else effective_host
    endpoint = urllib.parse.urlunsplit((scheme, netloc, "/api/internal/roster-sync", "", ""))

    payload = {
        "roster_preset": roster_preset,
        "action": action,
        "slug": slug,
        "roster": roster,
    }
    try:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            endpoint,
            data=body,
            headers={"Content-Type": "application/json; charset=utf-8"},
            method="POST",
        )
        with _NO_PROXY_OPENER.open(req, timeout=timeout) as resp:
            status = int(getattr(resp, "status", 200))
            return 200 <= status < 300
    except Exception:  # noqa: BLE001
        return False


def push_question_sync(
    event: str,
    question: dict[str, Any],
    *,
    pixel_url: str | None = None,
    timeout: float = DEFAULT_ROSTER_SYNC_TIMEOUT,
    root: Path | str | None = None,
) -> bool:
    """Best-effort loopback POST to `<pixel_url>/api/internal/questions-sync`."""
    if os.environ.get("AI_OFFICE_DISABLE_HTTP_PUSH") == "1":
        return False

    raw_url = pixel_url.strip() if pixel_url is not None else dia_chi_web(root)  # web của công ty ở `root`

    if not raw_url:
        return False

    try:
        parsed = urllib.parse.urlsplit(raw_url)
        scheme = parsed.scheme.lower()
        if scheme not in ("http", "https"):
            return False
        if parsed.username is not None or parsed.password is not None:
            return False
        if parsed.query or parsed.fragment:
            return False
        host = (parsed.hostname or "").strip().lower()
        if host not in _LOOPBACK_HOSTS:
            return False
        if parsed.path.rstrip("/") not in ("", "/api/internal/questions-sync"):
            return False
        port = parsed.port
    except ValueError:
        return False

    effective_host = "127.0.0.1" if host == "localhost" else (f"[{host}]" if ":" in host else host)
    netloc = f"{effective_host}:{port}" if port is not None else effective_host
    endpoint = urllib.parse.urlunsplit((scheme, netloc, "/api/internal/questions-sync", "", ""))

    payload = {"event": event, "question": question}
    try:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            endpoint,
            data=body,
            headers={"Content-Type": "application/json; charset=utf-8"},
            method="POST",
        )
        with _NO_PROXY_OPENER.open(req, timeout=timeout) as resp:
            status = int(getattr(resp, "status", 200))
            return 200 <= status < 300
    except Exception:  # noqa: BLE001
        return False
