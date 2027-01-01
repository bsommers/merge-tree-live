"""Unit tests for git_graph discovery on real temporary git repositories."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from merge_tree_live.git_graph import (
    GitHubPRCache,
    discover_repo_state,
    fetch_open_prs,
    match_pr_for_ref,
)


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

    def test_pr_matching_sorting_and_mocked_gh_discovery(self) -> None:
        prs_sample = {
            "feat/api-pr": {
                "number": 42,
                "title": "feat: add batch endpoint",
                "head_ref": "feat/api-pr",
                "base_ref": "main",
                "is_draft": False,
                "mergeable": "MERGEABLE",
                "conflict": False,
                "url": "https://github.com/acme/demo/pull/42",
            },
            "feat/draft-pr": {
                "number": 43,
                "title": "wip: draft conflict branch",
                "head_ref": "feat/draft-pr",
                "base_ref": "main",
                "is_draft": True,
                "mergeable": "CONFLICTING",
                "conflict": True,
                "url": "https://github.com/acme/demo/pull/43",
            },
        }
        # Direct and origin/ matching
        self.assertEqual(match_pr_for_ref("feat/api-pr", prs_sample)["number"], 42)
        self.assertEqual(match_pr_for_ref("origin/feat/api-pr", prs_sample)["number"], 42)
        self.assertIsNone(match_pr_for_ref("feat/no-pr", prs_sample))

        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "pr-repo"
            repo.mkdir()
            self._init_repo(repo)

            # Non-PR open branch
            _git(repo, "checkout", "-b", "feat/no-pr", "main")
            (repo / "nopr.txt").write_text("nopr\n", encoding="utf-8")
            _git(repo, "add", "nopr.txt")
            _git(repo, "commit", "-m", "feat: branch without PR")

            # Draft/conflicting PR branch
            _git(repo, "checkout", "-b", "feat/draft-pr", "main")
            (repo / "draft.txt").write_text("draft\n", encoding="utf-8")
            _git(repo, "add", "draft.txt")
            _git(repo, "commit", "-m", "wip: draft branch")

            # Ready PR branch
            _git(repo, "checkout", "-b", "feat/api-pr", "main")
            (repo / "api.txt").write_text("api\n", encoding="utf-8")
            _git(repo, "add", "api.txt")
            _git(repo, "commit", "-m", "feat: ready pr branch")
            _git(repo, "checkout", "main")

            state = discover_repo_state(repo, prs_by_branch=prs_sample, enable_github=False)
            self.assertEqual(state["stats"]["open_prs"], 2)
            self.assertEqual(state["stats"]["draft_prs"], 1)
            self.assertEqual(state["stats"]["conflict_prs"], 1)

            non_base_ids = [n["id"] for n in state["nodes"] if n["kind"] != "base"]
            # Ready PR sorts first, then draft PR, then non-PR open branch
            self.assertEqual(non_base_ids[:3], ["feat/api-pr", "feat/draft-pr", "feat/no-pr"])

            by_ref = {n["ref"]: n for n in state["nodes"]}
            api_node = by_ref["feat/api-pr"]
            self.assertTrue(api_node["has_pr"])
            self.assertTrue(api_node["pr_open"])
            self.assertEqual(api_node["pr"], "#42")
            self.assertEqual(api_node["pr_number"], 42)
            self.assertEqual(api_node["pr_title"], "feat: add batch endpoint")
            self.assertEqual(api_node["pr_url"], "https://github.com/acme/demo/pull/42")
            self.assertFalse(api_node["pr_draft"])
            self.assertFalse(api_node["pr_conflict"])

            draft_node = by_ref["feat/draft-pr"]
            self.assertTrue(draft_node["pr_draft"])
            self.assertTrue(draft_node["pr_conflict"])

            # Mocked gh pr list parsing
            fake_payload = json.dumps(
                [
                    {
                        "number": 99,
                        "title": "fix: parser edge case",
                        "headRefName": "feat/api-pr",
                        "baseRefName": "main",
                        "isDraft": False,
                        "mergeable": "MERGEABLE",
                        "url": "https://github.com/acme/demo/pull/99",
                    }
                ]
            )
            fake_proc = mock.Mock(returncode=0, stdout=fake_payload)
            with (
                mock.patch("merge_tree_live.git_graph._has_git_remote", return_value=True),
                mock.patch("merge_tree_live.git_graph.shutil.which", return_value="/usr/bin/gh"),
                mock.patch("merge_tree_live.git_graph.subprocess.run", return_value=fake_proc),
            ):
                fetched = fetch_open_prs(repo)
                self.assertIn("feat/api-pr", fetched)
                self.assertEqual(fetched["feat/api-pr"]["number"], 99)
                self.assertEqual(fetched["feat/api-pr"]["url"], "https://github.com/acme/demo/pull/99")

            # Graceful no-op when gh is absent
            with (
                mock.patch("merge_tree_live.git_graph._has_git_remote", return_value=True),
                mock.patch("merge_tree_live.git_graph.shutil.which", return_value=None),
            ):
                self.assertEqual(fetch_open_prs(repo), {})

            # GitHubPRCache returns immediately when disabled
            disabled_cache = GitHubPRCache(repo, enabled=False)
            self.assertEqual(disabled_cache.get(), {})


if __name__ == "__main__":
    unittest.main()
