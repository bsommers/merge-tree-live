"""Unit tests for git_graph discovery on real temporary git repositories."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from merge_tree_live.git_graph import discover_repo_state


def _git(cwd: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(cwd), *args],
        capture_output=True,
        text=True,
        check=True,
    )
    return proc.stdout.strip()


class TestGitGraph(unittest.TestCase):
    def _init_repo(self, root: Path) -> None:
        _git(root, "init", "-b", "main")
        _git(root, "config", "user.name", "Test User")
        _git(root, "config", "user.email", "test@example.com")
        (root / "README.md").write_text("# Demo Repo\n", encoding="utf-8")
        _git(root, "add", "README.md")
        _git(root, "commit", "-m", "chore: initial commit")
        _git(root, "tag", "v0.2.0")

    def test_branches_worktrees_tags_merges_and_dirty(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = tmp_path / "demo-repo"
            repo.mkdir()
            self._init_repo(repo)

            # Create a merged feature branch
            _git(repo, "checkout", "-b", "feat/merged-work")
            (repo / "merged.txt").write_text("done\n", encoding="utf-8")
            _git(repo, "add", "merged.txt")
            _git(
                repo,
                "commit",
                "-m",
                "feat: add merged work\n\nCo-Authored-By: Claude <noreply@anthropic.com>",
            )
            _git(repo, "checkout", "main")
            _git(repo, "merge", "--no-ff", "feat/merged-work", "-m", "merge feat/merged-work")
            _git(repo, "tag", "v1.2.3")

            # Create an active feature branch in a separate worktree with a dirty file
            wt_dir = tmp_path / ".codex" / "wt-active"
            wt_dir.parent.mkdir(parents=True, exist_ok=True)
            _git(repo, "worktree", "add", "-b", "feat/live-branch", str(wt_dir), "main")
            (wt_dir / "active.txt").write_text("committed\n", encoding="utf-8")
            _git(wt_dir, "add", "active.txt")
            _git(wt_dir, "commit", "-m", "feat: live commit")
            (wt_dir / "untracked.tmp").write_text("dirty\n", encoding="utf-8")

            # Create an integration branch merging another branch
            _git(repo, "checkout", "-b", "feat/second", "main")
            (repo / "second.txt").write_text("two\n", encoding="utf-8")
            _git(repo, "add", "second.txt")
            _git(repo, "commit", "-m", "feat: second")

            _git(repo, "checkout", "-b", "integration", "main")
            _git(repo, "merge", "--no-ff", "feat/second", "-m", "merge second")
            _git(repo, "merge", "--no-ff", "feat/live-branch", "-m", "merge live")
            _git(repo, "checkout", "main")

            state = discover_repo_state(repo)
            self.assertEqual(state["repo"]["base_ref"], "main")
            self.assertEqual(state["repo"]["latest_tag"], "v1.2.3")
            self.assertEqual(state["repo"]["worktree_count"], 2)

            by_ref = {n["ref"]: n for n in state["nodes"]}
            self.assertIn("main", by_ref)
            self.assertIn("feat/merged-work", by_ref)
            self.assertIn("feat/live-branch", by_ref)
            self.assertIn("integration", by_ref)

            # Merged branch is detected as merged into base and has Claude trailer
            merged_node = by_ref["feat/merged-work"]
            self.assertTrue(merged_node["merged"])
            self.assertIsNotNone(merged_node["agent"])
            self.assertEqual(merged_node["agent"]["id"], "claude")

            # Live worktree branch has dirty file count and Codex worktree detection
            live_node = by_ref["feat/live-branch"]
            self.assertEqual(live_node["dirty_count"], 1)
            self.assertIsNotNone(live_node["agent"])
            self.assertEqual(live_node["agent"]["id"], "codex")
            self.assertEqual(live_node["ahead"], 1)

            # Integration branch detected and merge edge exists from feat/second -> integration
            integ_node = by_ref["integration"]
            self.assertEqual(integ_node["kind"], "integration")
            edge_pairs = {(e["from"], e["to"]): e for e in state["edges"]}
            self.assertIn((by_ref["feat/second"]["id"], integ_node["id"]), edge_pairs)
            self.assertTrue(edge_pairs[(by_ref["feat/second"]["id"], integ_node["id"])]["merged"])

    def test_custom_config_overlay_with_private_track(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "overlay-repo"
            repo.mkdir()
            self._init_repo(repo)
            _git(repo, "checkout", "-b", "sec/patch-1")
            (repo / "fix.txt").write_text("patched\n", encoding="utf-8")
            _git(repo, "add", "fix.txt")
            _git(repo, "commit", "-m", "fix: security hardening")
            _git(repo, "checkout", "main")

            cfg = {
                "title": "Custom Topology",
                "private_label": "Security Advisory Track",
                "streams": {
                    "sec-patch": {
                        "ref": "sec/patch-1",
                        "label": "Security Patch 1",
                        "private": True,
                        "agent": "agy",
                        "target": "main",
                        "note": "Private staging branch",
                    },
                    "release-prep": {
                        "label": "Release Prep",
                        "status": "pending",
                        "parents": ["sec-patch"],
                        "private": False,
                    },
                },
            }
            (repo / ".merge-tree-live.json").write_text(json.dumps(cfg), encoding="utf-8")

            state = discover_repo_state(repo)
            self.assertEqual(state["title"], "Custom Topology")
            self.assertEqual(state["private_label"], "Security Advisory Track")
            self.assertEqual(state["stats"]["private_nodes"], 1)

            by_id = {n["id"]: n for n in state["nodes"]}
            self.assertIn("sec-patch", by_id)
            self.assertTrue(by_id["sec-patch"]["private"])
            self.assertEqual(by_id["sec-patch"]["agent"]["id"], "agy")
            self.assertIn("release-prep", by_id)

            edge_pairs = {(e["from"], e["to"]) for e in state["edges"]}
            self.assertIn(("sec-patch", "release-prep"), edge_pairs)
            self.assertIn(("sec-patch", "main"), edge_pairs)


if __name__ == "__main__":
    unittest.main()
