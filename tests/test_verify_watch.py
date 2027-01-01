"""Unit tests for pluggable worktree verification watcher."""

from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from merge_tree_live.verify_watch import inspect_worktree


class TestVerifyWatch(unittest.TestCase):
    def test_pass_status_and_summary_tsv(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wt = Path(tmp) / "wt-pass"
            vdir = wt / "target" / "verify"
            vdir.mkdir(parents=True)
            (vdir / "STATUS").write_text("PASS\n", encoding="utf-8")
            (vdir / "summary.tsv").write_text(
                "stage\tstatus\tsecs\n"
                "lint\tPASS\t2.1\n"
                "unit\tPASS\t5.4\n",
                encoding="utf-8",
            )
            res = inspect_worktree(wt)
            self.assertEqual(res["status"], "PASS")
            self.assertEqual(res["passed"], 2)
            self.assertEqual(res["failed"], 0)
            self.assertEqual(res["total"], 2)

    def test_fail_status_and_stage_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wt = Path(tmp) / "wt-fail"
            vdir = wt / ".verify"
            (vdir / "lint").mkdir(parents=True)
            (vdir / "integration").mkdir(parents=True)
            (vdir / "STATUS").write_text("FAIL\n", encoding="utf-8")
            (vdir / "lint" / "status").write_text("PASS\n", encoding="utf-8")
            (vdir / "integration" / "status").write_text("FAIL\n", encoding="utf-8")

            res = inspect_worktree(wt)
            self.assertEqual(res["status"], "FAIL")
            self.assertEqual(res["passed"], 1)
            self.assertEqual(res["failed"], 1)
            self.assertIn("integration", res["summary"])

    def test_running_live_stage_detection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            wt = Path(tmp) / "wt-run"
            vdir = wt / "target" / "verify"
            (vdir / "unit").mkdir(parents=True)
            (vdir / "e2e").mkdir(parents=True)
            (vdir / "unit" / "status").write_text("PASS\n", encoding="utf-8")
            # Active log with no status file yet indicates running stage
            (vdir / "e2e" / "log").write_text("running test 1...\n", encoding="utf-8")

            res = inspect_worktree(wt)
            self.assertEqual(res["status"], "RUNNING")
            self.assertEqual(res["passed"], 1)
            self.assertEqual(res["running"], 1)
            self.assertIn("e2e", res["summary"])

    def test_merge_tree_verify_json_and_external_target_root(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            wt = base / "wt-json"
            wt.mkdir()
            (wt / ".merge-tree-verify.json").write_text(
                json.dumps(
                    {
                        "status": "PASS",
                        "summary": "All 3 checks green",
                        "stages": [
                            {"name": "fmt", "status": "PASS", "secs": 0.4},
                            {"name": "unit", "status": "PASS", "secs": 1.2},
                            {"name": "smoke", "status": "PASS", "secs": 3.0},
                        ],
                    }
                ),
                encoding="utf-8",
            )
            res = inspect_worktree(wt)
            self.assertEqual(res["status"], "PASS")
            self.assertEqual(res["total"], 3)
            self.assertEqual(res["summary"], "All 3 checks green")

            # Test configured external target_root
            wt_ext = base / "feature-a"
            wt_ext.mkdir()
            ext_root = base / "shared-targets"
            ext_vdir = ext_root / "feature-a" / "verify"
            ext_vdir.mkdir(parents=True)
            (ext_vdir / "STATUS").write_text("PASS\n", encoding="utf-8")
            res_ext = inspect_worktree(wt_ext, target_roots=[ext_root])
            self.assertEqual(res_ext["status"], "PASS")


if __name__ == "__main__":
    unittest.main()
