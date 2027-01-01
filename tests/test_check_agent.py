"""The isolated branch check needs only its script and the detector."""

import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


class TestStandaloneCheck(unittest.TestCase):
    def test_branch_results_and_regression(self) -> None:
        root = Path(__file__).resolve().parents[1]
        with TemporaryDirectory() as directory:
            tree = Path(directory)
            script = tree / "scripts/check_agent.py"
            source = tree / "src/merge_tree_live/agents.py"
            for path in (script, source):
                path.parent.mkdir(parents=True)
                shutil.copyfile(root / path.relative_to(tree), path)

            def check():
                result = subprocess.run(
                    [sys.executable, "-I", "-B", "-S", str(script)],
                    cwd=tree / "src",
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=10,
                )
                self.assertEqual(result.stderr, "")
                return result.returncode, json.loads(result.stdout)

            expected = {"codex/task": "codex", "feature/task": None}
            self.assertEqual(check(), (0, {"ok": True, "branches": expected}))
            source.write_text("def detect_agent_from_branch(branch): return 'codex'\n")
            code, report = check()
            self.assertEqual(code, 1)
            self.assertFalse(report["ok"])
            self.assertEqual(report["branches"]["feature/task"], "codex")
            source.unlink()
            code, report = check()
            self.assertEqual(code, 1)
            self.assertFalse(report["ok"])
            self.assertFalse(list(tree.rglob("__pycache__")))
