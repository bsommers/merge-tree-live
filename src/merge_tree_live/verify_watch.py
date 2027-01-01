"""Pluggable verification status watcher for Git worktrees."""

from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
from typing import Any


def _iso_from_mtime(mtime: float | None) -> str | None:
    if mtime is None:
        return None
    return datetime.fromtimestamp(mtime, tz=timezone.utc).isoformat()


def _normalize_status(raw: str | None) -> str:
    if not raw:
        return "UNKNOWN"
    val = raw.strip().upper()
    if val in ("PASS", "PASSED", "OK", "GREEN", "SUCCESS"):
        return "PASS"
    if val in ("FAIL", "FAILED", "ERROR", "RED"):
        return "FAIL"
    if val in ("RUN", "RUNNING", "IN_PROGRESS", "ACTIVE", "PENDING"):
        return "RUNNING"
    if val in ("SKIP", "SKIPPED"):
        return "SKIP"
    if val in ("IDLE", "NONE"):
        return "IDLE"
    return val


def discover_git_target_roots(repo_path: str | Path) -> list[Path]:
    """Read any `<section>.targetRoot` values from git config without hardcoding names."""
    roots: list[Path] = []
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo_path), "config", "--get-regexp", r"\.targetRoot$"],
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
        if proc.returncode == 0:
            for line in proc.stdout.splitlines():
                parts = line.strip().split(None, 1)
                if len(parts) == 2 and parts[1].strip():
                    candidate = Path(parts[1].strip()).expanduser()
                    if candidate not in roots:
                        roots.append(candidate)
    except (OSError, subprocess.SubprocessError):
        pass
    return roots


def _parse_verify_json(path: Path) -> dict[str, Any] | None:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(raw, dict):
        return None

    stages: list[dict[str, Any]] = []
    raw_stages = raw.get("stages")
    if isinstance(raw_stages, list):
        for item in raw_stages:
            if not isinstance(item, dict):
                continue
            st = _normalize_status(str(item.get("status", "UNKNOWN")))
            stages.append(
                {
                    "name": str(item.get("name", "stage")),
                    "status": st,
                    "secs": item.get("secs"),
                }
            )

    passed = sum(1 for s in stages if s["status"] == "PASS")
    failed = sum(1 for s in stages if s["status"] == "FAIL")
    running = sum(1 for s in stages if s["status"] == "RUNNING")
    total = len(stages)

    status = _normalize_status(raw.get("status"))
    if status == "UNKNOWN" and total > 0:
        if running > 0:
            status = "RUNNING"
        elif failed > 0:
            status = "FAIL"
        elif passed == total:
            status = "PASS"

    summary = raw.get("summary")
    if not summary:
        if total > 0:
            summary = f"{status} {passed}/{total}"
            if running > 0:
                summary += f" ({running} running)"
        else:
            summary = status

    try:
        mtime = path.stat().st_mtime
    except OSError:
        mtime = None

    return {
        "status": status,
        "summary": str(summary),
        "passed": passed,
        "failed": failed,
        "running": running,
        "total": total,
        "stages": stages,
        "source": str(path),
        "updated_at": str(raw.get("updated_at") or _iso_from_mtime(mtime) or ""),
    }


def _parse_verify_dir(verify_dir: Path) -> dict[str, Any] | None:
    if not verify_dir.is_dir():
        return None

    status_file = verify_dir / "STATUS"
    summary_tsv = verify_dir / "summary.tsv"

    stages_by_name: dict[str, dict[str, Any]] = {}
    latest_mtime: float | None = None

    def _bump_mtime(p: Path) -> None:
        nonlocal latest_mtime
        try:
            mt = p.stat().st_mtime
            if latest_mtime is None or mt > latest_mtime:
                latest_mtime = mt
        except OSError:
            pass

    if summary_tsv.is_file():
        _bump_mtime(summary_tsv)
        try:
            for line in summary_tsv.read_text(encoding="utf-8", errors="replace").splitlines():
                stripped = line.strip()
                if not stripped or stripped.startswith("#"):
                    continue
                parts = stripped.split("\t")
                if len(parts) < 2:
                    parts = stripped.split()
                if len(parts) < 2:
                    continue
                name, st_raw = parts[0].strip(), parts[1].strip()
                if name.lower() in ("stage", "name") and st_raw.lower() == "status":
                    continue
                secs: float | None = None
                if len(parts) >= 3:
                    try:
                        secs = float(parts[2].strip().rstrip("s"))
                    except ValueError:
                        secs = None
                stages_by_name[name] = {
                    "name": name,
                    "status": _normalize_status(st_raw),
                    "secs": secs,
                }
        except OSError:
            pass

    # Scan per-stage directories (`<stage>/status` or active `<stage>/log`)
    try:
        for child in sorted(verify_dir.iterdir(), key=lambda p: p.name):
            if not child.is_dir():
                continue
            stage_status_file = child / "status"
            stage_log_file = child / "log"
            if stage_status_file.is_file():
                _bump_mtime(stage_status_file)
                try:
                    st_text = stage_status_file.read_text(encoding="utf-8", errors="replace").strip()
                except OSError:
                    st_text = ""
                first_tok = st_text.split()[0] if st_text else "RUNNING"
                st_norm = _normalize_status(first_tok)
                existing = stages_by_name.get(child.name, {"name": child.name, "secs": None})
                existing["status"] = st_norm
                stages_by_name[child.name] = existing
            elif stage_log_file.is_file() and child.name not in stages_by_name:
                # Log exists without a completed status file => live running stage
                _bump_mtime(stage_log_file)
                stages_by_name[child.name] = {
                    "name": child.name,
                    "status": "RUNNING",
                    "secs": None,
                }
    except OSError:
        pass

    top_status: str | None = None
    top_mtime: float | None = None
    if status_file.is_file():
        _bump_mtime(status_file)
        try:
            top_mtime = status_file.stat().st_mtime
            raw_top = status_file.read_text(encoding="utf-8", errors="replace").strip()
            first = raw_top.splitlines()[0].strip().split()[0] if raw_top else ""
            if first:
                top_status = _normalize_status(first)
        except OSError:
            pass

    if top_status is None and not stages_by_name:
        return None

    stages = list(stages_by_name.values())
    passed = sum(1 for s in stages if s["status"] == "PASS")
    failed = sum(1 for s in stages if s["status"] == "FAIL")
    running = sum(1 for s in stages if s["status"] == "RUNNING")
    total = len(stages)

    # Determine overall status: live RUNNING stage always takes precedence,
    # or newer stage files than STATUS indicate an in-flight run.
    if running > 0:
        status = "RUNNING"
    elif top_status is not None and (
        top_mtime is None or latest_mtime is None or top_mtime >= latest_mtime - 0.5
    ):
        status = top_status
    elif failed > 0:
        status = "FAIL"
    elif total > 0 and passed == total:
        status = "PASS"
    elif top_status is not None:
        status = top_status
    else:
        status = "UNKNOWN"

    if total > 0:
        if status == "RUNNING":
            active_names = [s["name"] for s in stages if s["status"] == "RUNNING"]
            label = ", ".join(active_names[:3])
            summary = f"RUNNING {passed}/{total} ({label})"
        elif status == "FAIL":
            fail_names = [s["name"] for s in stages if s["status"] == "FAIL"]
            label = ", ".join(fail_names[:3])
            summary = f"FAIL {passed}/{total}" + (f" ({label})" if label else "")
        else:
            summary = f"{status} {passed}/{total}"
    else:
        summary = status

    return {
        "status": status,
        "summary": summary,
        "passed": passed,
        "failed": failed,
        "running": running,
        "total": total,
        "stages": stages,
        "source": str(verify_dir),
        "updated_at": _iso_from_mtime(latest_mtime),
    }


def _candidate_verify_dirs(
    worktree: Path,
    target_roots: list[Path] | None = None,
) -> list[Path]:
    candidates: list[Path] = [
        worktree / ".verify",
        worktree / "target" / "verify",
    ]

    env_target = os.environ.get("CARGO_TARGET_DIR")
    roots: list[Path] = []
    if env_target:
        roots.append(Path(env_target).expanduser())
    if target_roots:
        for r in target_roots:
            p = Path(r).expanduser()
            if p not in roots:
                roots.append(p)

    wt_name = worktree.name
    for root in roots:
        for sub in (root / wt_name / "verify", root / "verify"):
            if sub not in candidates:
                candidates.append(sub)

    return candidates


def inspect_worktree(
    worktree_path: str | Path | None,
    *,
    target_roots: list[Path] | None = None,
) -> dict[str, Any]:
    """Inspect a worktree for verification results across supported conventions."""
    empty: dict[str, Any] = {
        "status": "IDLE",
        "summary": "No verify run",
        "passed": 0,
        "failed": 0,
        "running": 0,
        "total": 0,
        "stages": [],
        "source": None,
        "updated_at": None,
    }
    if not worktree_path:
        return empty

    worktree = Path(worktree_path)
    if not worktree.exists():
        return empty

    # 1. Explicit `.merge-tree-verify.json` takes top priority.
    json_file = worktree / ".merge-tree-verify.json"
    if json_file.is_file():
        parsed = _parse_verify_json(json_file)
        if parsed is not None:
            return parsed

    # 2. Check `.verify`, `target/verify`, and configured target_roots.
    for vdir in _candidate_verify_dirs(worktree, target_roots=target_roots):
        parsed = _parse_verify_dir(vdir)
        if parsed is not None:
            return parsed

    return empty
