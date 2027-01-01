"""Integration tests for the loopback HTTP dashboard server."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from merge_tree_live.server import create_server


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, check=True)


class TestServer(unittest.TestCase):
    def test_endpoints_html_state_health_refresh_and_404(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "srv-repo"
            repo.mkdir()
            _git(repo, "init", "-b", "main")
            _git(repo, "config", "user.name", "Test User")
            _git(repo, "config", "user.email", "test@example.com")
            (repo / "index.txt").write_text("hello\n", encoding="utf-8")
            _git(repo, "add", "index.txt")
            _git(repo, "commit", "-m", "chore: seed")

            server = create_server(repo_path=repo, host="127.0.0.1", port=0, interval=2.5, enable_github=False)
            port = server.server_address[1]
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            base_url = f"http://127.0.0.1:{port}"

            try:
                # GET /
                with urlopen(f"{base_url}/", timeout=5) as resp:
                    self.assertEqual(resp.status, 200)
                    self.assertIn("text/html", resp.headers.get("Content-Type", ""))
                    html = resp.read().decode("utf-8")
                    self.assertIn("Interactive Merge DAG", html)
                    self.assertIn("/api/state", html)
                    for marker in (
                        'id="dag-viewport"',
                        'id="btn-dag-zoom-out"',
                        'id="dag-zoom-readout"',
                        'id="btn-dag-zoom-in"',
                        'id="btn-dag-fit"',
                        'id="btn-dag-reset"',
                        'id="btn-dag-autofit"',
                        'id="btn-dag-fullscreen"',
                        "ResizeObserver",
                        'id="pill-view-open"',
                        'id="pill-view-prs"',
                        'id="pill-view-all"',
                        "Open Only",
                        "PRs Only",
                        "let hideMerged = true;",
                    ):
                        self.assertIn(marker, html)

                # GET /api/health
                with urlopen(f"{base_url}/api/health", timeout=5) as resp:
                    self.assertEqual(resp.status, 200)
                    health = json.loads(resp.read().decode("utf-8"))
                    self.assertTrue(health["ok"])
                    self.assertEqual(health["repo"], "srv-repo")

                # GET /api/state
                with urlopen(f"{base_url}/api/state", timeout=5) as resp:
                    self.assertEqual(resp.status, 200)
                    state = json.loads(resp.read().decode("utf-8"))
                    self.assertEqual(state["repo"]["base_ref"], "main")
                    self.assertGreaterEqual(len(state["nodes"]), 1)
                    self.assertIn("edges", state)
                    self.assertIn("stats", state)

                # GET /api/refresh
                with urlopen(f"{base_url}/api/refresh", timeout=5) as resp:
                    self.assertEqual(resp.status, 200)
                    refreshed_get = json.loads(resp.read().decode("utf-8"))
                    self.assertEqual(refreshed_get["repo"]["name"], "srv-repo")

                # POST /api/refresh
                req = Request(f"{base_url}/api/refresh", data=b"", method="POST")
                with urlopen(req, timeout=5) as resp:
                    self.assertEqual(resp.status, 200)
                    refreshed = json.loads(resp.read().decode("utf-8"))
                    self.assertEqual(refreshed["repo"]["name"], "srv-repo")

                # GET /unknown -> 404
                with self.assertRaises(HTTPError) as ctx:
                    urlopen(f"{base_url}/does-not-exist", timeout=5)
                try:
                    self.assertEqual(ctx.exception.code, 404)
                finally:
                    ctx.exception.close()
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=3)


if __name__ == "__main__":
    unittest.main()
