"""Unit tests for atomic progress storage and CLI subcommands."""

from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from merge_tree_live.cli import _normalize_argv, main
from merge_tree_live.progress import load_progress


def _git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, check=True)


class TestProgressAndCli(unittest.TestCase):
    def _make_repo(self, path: Path) -> None:
        path.mkdir(parents=True, exist_ok=True)
        _git(path, "init", "-b", "main")
        _git(path, "config", "user.name", "Test User")
        _git(path, "config", "user.email", "test@example.com")
        (path / "app.py").write_text("print('ok')\n", encoding="utf-8")
        _git(path, "add", "app.py")
        _git(path, "commit", "-m", "chore: init")

    def _run_cli(self, *args: str) -> tuple[int, str, str]:
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            rc = main(list(args))
        return rc, stdout.getvalue(), stderr.getvalue()

    def test_init_set_stream_set_wave_and_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "cli-repo"
            self._make_repo(repo)
            prog = repo / ".merge-tree-progress.json"

            # 1. init-progress
            rc, out, _ = self._run_cli("init-progress", "--repo", str(repo), "--progress", str(prog))
            self.assertEqual(rc, 0)
            self.assertTrue(prog.is_file())
            self.assertIn("Initialized", out)

            # Second init without --force fails safely
            rc2, _, err2 = self._run_cli("init-progress", "--repo", str(repo), "--progress", str(prog))
            self.assertEqual(rc2, 1)
            self.assertIn("already exists", err2)

            # 2. set-stream
            rc, out, _ = self._run_cli(
                "set-stream",
                "--repo",
                str(repo),
                "--progress",
                str(prog),
                "--id",
                "auth-refactor",
                "--status",
                "in_progress",
                "--agent",
                "claude",
                "--label",
                "Auth Refactor",
                "--ref",
                "feat/auth",
                "--note",
                "Implementing token rotation",
                "--private",
            )
            self.assertEqual(rc, 0)
            entry = json.loads(out)
            self.assertEqual(entry["id"], "auth-refactor")
            self.assertTrue(entry["private"])

            # 3. set-wave
            rc, _, _ = self._run_cli(
                "set-wave",
                "--repo",
                str(repo),
                "--progress",
                str(prog),
                "--wave",
                "Wave 1: Core",
                "--wave-status",
                "in_progress",
                "--item",
                "Auth Refactor",
                "--item-status",
                "done",
                "--detail",
                "Unit tests passing",
            )
            self.assertEqual(rc, 0)

            # 4. snapshot --json
            rc, snap_out, _ = self._run_cli(
                "snapshot",
                "--repo",
                str(repo),
                "--progress",
                str(prog),
                "--json",
            )
            self.assertEqual(rc, 0)
            snap = json.loads(snap_out)
            self.assertEqual(snap["repo"]["name"], "cli-repo")
            by_id = {n["id"]: n for n in snap["nodes"]}
            self.assertIn("auth-refactor", by_id)
            self.assertEqual(by_id["auth-refactor"]["agent"]["id"], "claude")
            self.assertTrue(by_id["auth-refactor"]["private"])
            self.assertEqual(len(snap["waves"]), 1)
            self.assertEqual(snap["stats"]["wave_progress_pct"], 100)

            # Ensure no leftover temp files remain from atomic writes
            leftovers = [p for p in repo.iterdir() if p.name.endswith(".tmp")]
            self.assertEqual(leftovers, [])

    def test_legacy_harmonize_progress_compatibility(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "legacy-repo"
            self._make_repo(repo)
            legacy = repo / ".harmonize-progress.json"
            legacy.write_text(
                json.dumps(
                    {
                        "title": "Legacy Plan",
                        "streams": [
                            {"id": "s1", "label": "Stream 1", "status": "merged", "agent": "codex"}
                        ],
                        "waves": [
                            {
                                "name": "Wave A",
                                "status": "done",
                                "tasks": [{"title": "Task 1", "status": "completed"}],
                            }
                        ],
                        "hosts": {"builder-1": {"role": "linux", "status": "active"}},
                        "decisions": ["Use squash merges for feature branches"],
                    }
                ),
                encoding="utf-8",
            )
            loaded = load_progress(legacy)
            self.assertIn("s1", loaded["streams"])
            self.assertEqual(loaded["waves"][0]["title"], "Wave A")
            self.assertEqual(loaded["waves"][0]["done"], 1)
            self.assertEqual(loaded["hosts"][0]["name"], "builder-1")
            self.assertEqual(loaded["decisions"][0]["title"], "Use squash merges for feature branches")

    def test_default_serve_argv_normalization_and_text_snapshot(self) -> None:
        self.assertEqual(_normalize_argv([]), ["serve"])
        self.assertEqual(_normalize_argv(["--repo", "/tmp/demo"]), ["serve", "--repo", "/tmp/demo"])
        self.assertEqual(_normalize_argv(["snapshot", "--json"]), ["snapshot", "--json"])
        self.assertEqual(_normalize_argv(["--help"]), ["--help"])

        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "txt-repo"
            self._make_repo(repo)
            rc, out, _ = self._run_cli("snapshot", "--repo", str(repo), "--no-github")
            self.assertEqual(rc, 0)
            self.assertIn("txt-repo", out)
            self.assertIn("base=main", out)


if __name__ == "__main__":
    unittest.main()
