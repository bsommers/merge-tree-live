"""Loopback ThreadingHTTPServer for the live merge-tree dashboard."""

from __future__ import annotations

from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import threading
import time
from typing import Any
from urllib.parse import urlparse

from . import __version__
from .git_graph import GitHubPRCache, discover_repo_state
from .ui import render_dashboard_html


class LiveStateCache:
    """Thread-safe snapshot cache with on-demand immediate refresh."""

    def __init__(
        self,
        repo_path: str | Path = ".",
        *,
        progress_path: str | Path | None = None,
        config_path: str | Path | None = None,
        days: int = 14,
        max_branches: int = 40,
        min_ttl: float = 0.5,
        enable_github: bool = True,
        pr_ttl: float = 60.0,
    ) -> None:
        self.repo_path = Path(repo_path).expanduser().resolve()
        self.progress_path = progress_path
        self.config_path = config_path
        self.days = days
        self.max_branches = max_branches
        self.min_ttl = min_ttl
        self.enable_github = enable_github
        self._pr_cache = GitHubPRCache(self.repo_path, enabled=enable_github, ttl=pr_ttl)
        self._lock = threading.Lock()
        self._state: dict[str, Any] | None = None
        self._last_refresh_mono: float = 0.0

    def get(self, *, force: bool = False) -> dict[str, Any]:
        with self._lock:
            now = time.monotonic()
            if force or self._state is None or (now - self._last_refresh_mono) >= self.min_ttl:
                prs = self._pr_cache.get(trigger_refresh=True)
                self._state = discover_repo_state(
                    self.repo_path,
                    progress_path=self.progress_path,
                    config_path=self.config_path,
                    days=self.days,
                    max_branches=self.max_branches,
                    prs_by_branch=prs,
                    enable_github=False,
                )
                self._last_refresh_mono = time.monotonic()
            return self._state

    def refresh(self) -> dict[str, Any]:
        return self.get(force=True)


class MergeTreeHTTPServer(ThreadingHTTPServer):
    """ThreadingHTTPServer carrying the state cache and default refresh interval."""

    allow_reuse_address = True
    daemon_threads = True

    def __init__(
        self,
        server_address: tuple[str, int],
        cache: LiveStateCache,
        default_interval: float = 2.5,
    ) -> None:
        self.cache = cache
        self.default_interval = default_interval
        super().__init__(server_address, MergeTreeRequestHandler)


class MergeTreeRequestHandler(BaseHTTPRequestHandler):
    """HTTP request handler for `/`, `/api/state`, `/api/health`, `/api/refresh`."""

    server: MergeTreeHTTPServer  # type: ignore[assignment]

    def log_message(self, format: str, *args: Any) -> None:
        # Suppress default stderr access logs to keep terminal output clean.
        return

    def _send_bytes(
        self,
        payload: bytes,
        *,
        status: int = HTTPStatus.OK,
        content_type: str = "application/json; charset=utf-8",
    ) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def _send_json(self, obj: dict[str, Any], *, status: int = HTTPStatus.OK) -> None:
        body = json.dumps(obj, separators=(",", ":")).encode("utf-8")
        self._send_bytes(body, status=status, content_type="application/json; charset=utf-8")

    def do_GET(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            html = render_dashboard_html(default_interval=self.server.default_interval)
            self._send_bytes(
                html.encode("utf-8"),
                status=HTTPStatus.OK,
                content_type="text/html; charset=utf-8",
            )
            return

        if path == "/api/state":
            state = self.server.cache.get(force=False)
            self._send_json(state)
            return

        if path == "/api/refresh":
            state = self.server.cache.refresh()
            self._send_json(state)
            return

        if path == "/api/health":
            state = self.server.cache.get(force=False)
            self._send_json(
                {
                    "ok": True,
                    "version": __version__,
                    "repo": state["repo"]["name"],
                    "updated_at": state["generated_at"],
                }
            )
            return

        self._send_json({"error": "Not found", "path": path}, status=HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:  # noqa: N802
        path = urlparse(self.path).path
        if path == "/api/refresh":
            # Drain any optional request body cleanly.
            length = int(self.headers.get("Content-Length", "0") or "0")
            if length > 0:
                self.rfile.read(min(length, 65536))
            state = self.server.cache.refresh()
            self._send_json(state)
            return
        self._send_json({"error": "Method not allowed", "path": path}, status=HTTPStatus.METHOD_NOT_ALLOWED)


def create_server(
    *,
    repo_path: str | Path = ".",
    host: str = "127.0.0.1",
    port: int = 8765,
    interval: float = 2.5,
    progress_path: str | Path | None = None,
    config_path: str | Path | None = None,
    days: int = 14,
    max_branches: int = 40,
    enable_github: bool = True,
) -> MergeTreeHTTPServer:
    """Create a configured `MergeTreeHTTPServer` (supports `port=0` for ephemeral port)."""
    cache = LiveStateCache(
        repo_path,
        progress_path=progress_path,
        config_path=config_path,
        days=days,
        max_branches=max_branches,
        enable_github=enable_github,
    )
    # Warm initial snapshot so first request is instant.
    cache.refresh()
    return MergeTreeHTTPServer((host, port), cache=cache, default_interval=interval)
