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

from merge_tree_live.git_graph import compute_merge_readiness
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
                        'id="dag-layout-select"',
                        'value="layered-lr"',
                        'value="layered-tb"',
                        'value="force"',
                        'value="radial"',
                        'value="lanes"',
                        'id="btn-dag-reset-layout"',
                        "Reset layout",
                        'id="btn-dag-unpin-all"',
                        "Unpin all",
                        'id="dag-pins-bar"',
                        "lockedPins",
                        "togglePinNode",
                        "clearLockedPins",
                        "homeToNode",
                        "Pin to board",
                        "Center / Home",
                        "node-pin-btn",
                        "pin-chip-home",
                        "pin-chip-remove",
                        "is-locked-pin",
                        "mtl-pins:",
                        "pinnedPos",
                        "clearPinnedPositions",
                        "computeEdgePath",
                        "layoutLayeredLR",
                        "layoutLayeredTB",
                        "layoutForce",
                        "layoutRadial",
                        "layoutLanes",
                        "resolveRectOverlaps",
                        'addEventListener("pointerdown"',
                        "ev.stopPropagation()",
                        "data-from",
                        "data-to",
                        "ResizeObserver",
                        'id="pill-view-open"',
                        'id="pill-view-prs"',
                        'id="pill-view-all"',
                        "Open Only",
                        "PRs Only",
                        "let hideMerged = true;",
                        "computeDependencyPath",
                        "computeMergeReadiness",
                        "path-active",
                        "path-dimmed",
                        "opacity: 0.22;",
                        "dep-chip",
                        "Upstream (",
                        "Downstream (",
                        "<th>Merge Readiness</th>",
                        "merge-readiness-pill",
                        "arrow-active",
                        "Baseline",
                        "Merged",
                        "Ready to merge",
                        "Still to merge",
                        "Needs rebase",
                        "Verifying",
                        "Blocked / Failed",
                        "Dirty / WIP",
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
                    self.assertEqual(state["nodes"][0]["merge_readiness"]["label"], "Baseline")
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

    def test_merge_readiness_indicators_and_dependency_path_state(self) -> None:
        cases = [
            ({"kind": "base", "status": "base"}, "Baseline"),
            ({"kind": "tag", "status": "active"}, "Baseline"),
            ({"kind": "branch", "merged": True, "status": "merged"}, "Merged"),
            ({"kind": "branch", "status": "failed", "verify": {"status": "IDLE"}}, "Blocked / Failed"),
            ({"kind": "branch", "status": "active", "verify": {"status": "FAIL"}}, "Blocked / Failed"),
            ({"kind": "branch", "status": "in_progress", "verify": {"status": "RUNNING"}}, "Verifying"),
            ({"kind": "branch", "dirty_count": 2, "verify": {"status": "PASS"}}, "Dirty / WIP"),
            ({"kind": "branch", "status": "wip", "verify": {"status": "IDLE"}}, "Dirty / WIP"),
            ({"kind": "branch", "behind": 3, "dirty_count": 0, "verify": {"status": "PASS"}}, "Needs rebase"),
            (
                {
                    "kind": "branch",
                    "behind": 0,
                    "pr_mergeable": "CONFLICTING",
                    "pr_conflict": True,
                    "verify": {"status": "IDLE"},
                },
                "Needs rebase",
            ),
            ({"kind": "branch", "pr_draft": True, "behind": 0, "dirty_count": 0}, "Dirty / WIP"),
            (
                {"kind": "branch", "ahead": 2, "behind": 0, "dirty_count": 0, "verify": {"status": "PASS"}},
                "Ready to merge",
            ),
            (
                {
                    "kind": "branch",
                    "ahead": 1,
                    "behind": 0,
                    "dirty_count": 0,
                    "pr_open": True,
                    "has_pr": True,
                    "pr_mergeable": "MERGEABLE",
                    "verify": {"status": "IDLE"},
                },
                "Ready to merge",
            ),
            (
                {"kind": "branch", "ahead": 1, "behind": 0, "dirty_count": 0, "verify": {"status": "IDLE"}},
                "Still to merge",
            ),
        ]
        for node, expected_label in cases:
            with self.subTest(expected=expected_label, node=node):
                self.assertEqual(compute_merge_readiness(node)["label"], expected_label)

        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "readiness-repo"
            repo.mkdir()
            _git(repo, "init", "-b", "main")
            _git(repo, "config", "user.name", "Test User")
            _git(repo, "config", "user.email", "test@example.com")
            (repo / "base.txt").write_text("v1\n", encoding="utf-8")
            _git(repo, "add", "base.txt")
            _git(repo, "commit", "-m", "chore: seed")

            _git(repo, "checkout", "-b", "feat/behind")
            (repo / "behind.txt").write_text("b1\n", encoding="utf-8")
            _git(repo, "add", "behind.txt")
            _git(repo, "commit", "-m", "feat: behind")

            _git(repo, "checkout", "main")
            (repo / "base.txt").write_text("v2\n", encoding="utf-8")
            _git(repo, "add", "base.txt")
            _git(repo, "commit", "-m", "chore: advance main")

            _git(repo, "checkout", "-b", "feat/ahead")
            (repo / "ahead.txt").write_text("a1\n", encoding="utf-8")
            _git(repo, "add", "ahead.txt")
            _git(repo, "commit", "-m", "feat: ahead")
            (repo / "scratch.tmp").write_text("wip\n", encoding="utf-8")

            server = create_server(repo_path=repo, host="127.0.0.1", port=0, interval=2.5, enable_github=False)
            port = server.server_address[1]
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                with urlopen(f"http://127.0.0.1:{port}/api/state", timeout=5) as resp:
                    state = json.loads(resp.read().decode("utf-8"))
                by_ref = {n["ref"]: n for n in state["nodes"]}
                self.assertEqual(by_ref["main"]["merge_readiness"]["label"], "Baseline")
                self.assertEqual(by_ref["feat/behind"]["merge_readiness"]["label"], "Needs rebase")
                self.assertEqual(by_ref["feat/ahead"]["merge_readiness"]["label"], "Dirty / WIP")
                edge_pairs = {(e["from"], e["to"]) for e in state["edges"]}
                self.assertIn((by_ref["main"]["id"], by_ref["feat/behind"]["id"]), edge_pairs)
                self.assertIn((by_ref["main"]["id"], by_ref["feat/ahead"]["id"]), edge_pairs)
            finally:
                server.shutdown()
                server.server_close()
                thread.join(timeout=3)


if __name__ == "__main__":
    unittest.main()
