"""Smoke-test branch attribution directly from source without installing the package."""

import json
from pathlib import Path
import runpy

SOURCE = Path(__file__).resolve().parents[1] / "src/merge_tree_live/agents.py"
EXPECTED = {"codex/task": "codex", "feature/task": None}


def main() -> int:
    try:
        detect = runpy.run_path(str(SOURCE))["detect_agent_from_branch"]
        branches = {branch: detect(branch) for branch in EXPECTED}
    except (OSError, ImportError, SyntaxError, KeyError, TypeError):
        print(json.dumps({"ok": False, "error": "branch detector unavailable"}))
        return 1
    ok = branches == EXPECTED
    print(json.dumps({"ok": ok, "branches": branches}, separators=(",", ":")))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
