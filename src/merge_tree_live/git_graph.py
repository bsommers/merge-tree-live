"""Generic Git repository, worktree, and merge-DAG discovery."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import re
import shutil
import subprocess
import threading
import time
from typing import Any

from .agents import detect_agent
from .progress import (
    load_json_file,
    load_progress,
    normalize_streams_map,
    resolve_config_path,
    resolve_progress_path,
    utc_now_iso,
)
from .verify_watch import discover_git_target_roots, inspect_worktree

_SEMVER_RE = re.compile(r"^v?\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")
_INTEGRATION_NAME_RE = re.compile(
    r"^(?:origin/)?(?:integration|develop|dev|next|staging|release(?:/.*)?|harmonize.*)$",
    re.IGNORECASE,
)


def _run_git(repo: Path, args: list[str], timeout: float = 10.0) -> tuple[int, str]:
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo), *args],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return proc.returncode, proc.stdout
    except (OSError, subprocess.SubprocessError):
        return 1, ""


def _has_git_remote(repo: Path) -> bool:
    rc, out = _run_git(repo, ["remote"], timeout=3.0)
    return rc == 0 and bool(out.strip())


def fetch_open_prs(repo: Path, *, timeout: float = 4.0) -> dict[str, dict[str, Any]]:
    """Query open GitHub PRs via `gh pr list`; gracefully returns `{}` if unavailable."""
    if not _has_git_remote(repo):
        return {}
    if shutil.which("gh") is None:
        return {}
    try:
        proc = subprocess.run(
            [
                "gh",
                "pr",
                "list",
                "--state",
                "open",
                "--limit",
                "100",
                "--json",
                "number,title,headRefName,baseRefName,isDraft,mergeable,url",
            ],
            cwd=str(repo),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return {}

    if proc.returncode != 0 or not proc.stdout.strip():
        return {}

    try:
        raw = json.loads(proc.stdout)
    except ValueError:
        return {}
    if not isinstance(raw, list):
        return {}

    prs_by_branch: dict[str, dict[str, Any]] = {}
    for item in raw:
        if not isinstance(item, dict):
            continue
        head = str(item.get("headRefName") or "").strip()
        if not head:
            continue
        num_raw = item.get("number")
        try:
            num_int = int(num_raw) if num_raw is not None else None
        except (TypeError, ValueError):
            num_int = None
        mergeable = str(item.get("mergeable") or "").strip().upper()
        prs_by_branch[head] = {
            "number": num_int,
            "title": str(item.get("title") or "").strip(),
            "head_ref": head,
            "base_ref": str(item.get("baseRefName") or "").strip(),
            "is_draft": bool(item.get("isDraft", False)),
            "mergeable": mergeable,
            "conflict": mergeable == "CONFLICTING",
            "url": str(item.get("url") or "").strip(),
        }
    return prs_by_branch


def match_pr_for_ref(
    ref_name: str,
    prs_by_branch: dict[str, dict[str, Any]] | None,
) -> dict[str, Any] | None:
    """Match an open PR by `headRefName` against `branch` or `origin/branch`."""
    if not prs_by_branch or not ref_name:
        return None
    if ref_name in prs_by_branch:
        return prs_by_branch[ref_name]
    if ref_name.startswith("origin/"):
        short = ref_name[len("origin/"):]
        if short in prs_by_branch:
            return prs_by_branch[short]
    else:
        origin_key = f"origin/{ref_name}"
        if origin_key in prs_by_branch:
            return prs_by_branch[origin_key]
    return None


def _build_pr_fields(pr_info: dict[str, Any] | None, overlay_pr: Any = None) -> dict[str, Any]:
    if pr_info:
        num = pr_info.get("number")
        pr_label = f"#{num}" if num is not None else (str(overlay_pr).strip() if overlay_pr is not None else "")
        return {
            "pr": pr_label,
            "pr_number": num,
            "pr_title": str(pr_info.get("title") or ""),
            "pr_url": str(pr_info.get("url") or ""),
            "pr_base": str(pr_info.get("base_ref") or ""),
            "pr_draft": bool(pr_info.get("is_draft", False)),
            "pr_mergeable": str(pr_info.get("mergeable") or ""),
            "pr_conflict": bool(pr_info.get("conflict", False)),
            "pr_open": True,
            "has_pr": bool(pr_label or num is not None),
        }

    raw = str(overlay_pr).strip() if overlay_pr is not None else ""
    pr_num: int | None = None
    pr_url = ""
    pr_label = ""
    if raw:
        if raw.startswith(("http://", "https://")):
            pr_url = raw
            m_url = re.search(r"/pull/(\d+)", raw)
            if m_url:
                pr_num = int(m_url.group(1))
                pr_label = f"#{pr_num}"
            else:
                pr_label = raw
        else:
            m_num = re.fullmatch(r"(?:PR\s*)?#?(\d+)", raw, flags=re.IGNORECASE)
            if m_num:
                pr_num = int(m_num.group(1))
                pr_label = f"#{pr_num}"
            else:
                pr_label = raw
    return {
        "pr": pr_label,
        "pr_number": pr_num,
        "pr_title": "",
        "pr_url": pr_url,
        "pr_base": "",
        "pr_draft": False,
        "pr_mergeable": "",
        "pr_conflict": False,
        "pr_open": False,
        "has_pr": bool(pr_label or pr_num is not None),
    }


class GitHubPRCache:
    """Non-blocking background TTL cache for open GitHub PRs."""

    def __init__(
        self,
        repo_path: str | Path,
        *,
        enabled: bool = True,
        ttl: float = 60.0,
        timeout: float = 4.0,
    ) -> None:
        self.repo_path = resolve_repo_root(repo_path)
        self.enabled = enabled
        self.ttl = max(5.0, float(ttl))
        self.timeout = max(0.5, float(timeout))
        self._lock = threading.Lock()
        self._prs: dict[str, dict[str, Any]] = {}
        self._last_fetch_mono: float = 0.0
        self._has_fetched: bool = False
        self._fetching: bool = False

    def get(self, *, trigger_refresh: bool = True) -> dict[str, dict[str, Any]]:
        if not self.enabled:
            return {}
        should_spawn = False
        with self._lock:
            snapshot = dict(self._prs)
            now = time.monotonic()
            stale = (not self._has_fetched) or ((now - self._last_fetch_mono) >= self.ttl)
            if trigger_refresh and stale and not self._fetching:
                self._fetching = True
                should_spawn = True
        if should_spawn:
            thread = threading.Thread(target=self._refresh_worker, name="mtl-gh-pr", daemon=True)
            thread.start()
        return snapshot

    def _refresh_worker(self) -> None:
        try:
            prs = fetch_open_prs(self.repo_path, timeout=self.timeout)
        except Exception:
            prs = {}
        finally:
            with self._lock:
                self._prs = prs
                self._last_fetch_mono = time.monotonic()
                self._has_fetched = True
                self._fetching = False


def compute_merge_readiness(node: dict[str, Any]) -> dict[str, str]:
    """Compute explicit merge-readiness status indicator for a graph node."""
    kind = str(node.get("kind") or "").lower()
    status = str(node.get("status") or "").lower()
    verify = node.get("verify") if isinstance(node.get("verify"), dict) else {}
    ver_status = str(verify.get("status") or "IDLE").upper()
    dirty_count = int(node.get("dirty_count") or 0)
    behind_raw = node.get("behind_base") if node.get("behind_base") is not None else node.get("behind")
    behind_base = int(behind_raw or 0)
    pr_mergeable = str(node.get("pr_mergeable") or "").upper()
    pr_conflict = bool(node.get("pr_conflict", False))
    pr_draft = bool(node.get("pr_draft", False))
    pr_open = bool(node.get("pr_open", False))
    has_pr = bool(node.get("has_pr", False))
    merged = bool(node.get("merged", False))

    if kind in ("base", "tag") or status == "base":
        return {"key": "baseline", "label": "Baseline"}
    if merged or status in ("merged", "done"):
        return {"key": "merged", "label": "Merged"}
    if ver_status == "FAIL" or status in ("failed", "blocked"):
        return {"key": "blocked", "label": "Blocked / Failed"}
    if ver_status == "RUNNING" or status in ("in_progress", "running"):
        return {"key": "verifying", "label": "Verifying"}
    if dirty_count > 0 or status in ("dirty", "wip") or bool(node.get("wip", False)):
        return {"key": "dirty", "label": "Dirty / WIP"}
    if behind_base > 0 or pr_mergeable == "CONFLICTING" or pr_conflict:
        return {"key": "rebase", "label": "Needs rebase"}
    if pr_draft:
        return {"key": "dirty", "label": "Dirty / WIP"}
    if behind_base == 0 and dirty_count == 0 and (
        ver_status == "PASS"
        or ((pr_open or has_pr) and pr_mergeable == "MERGEABLE")
    ):
        return {"key": "ready", "label": "Ready to merge"}
    return {"key": "still", "label": "Still to merge"}


def resolve_repo_root(repo_path: str | Path) -> Path:
    """Resolve the git toplevel directory for `repo_path`."""
    candidate = Path(repo_path).expanduser().resolve()
    rc, out = _run_git(candidate, ["rev-parse", "--show-toplevel"])
    if rc == 0 and out.strip():
        return Path(out.strip()).resolve()
    return candidate


def _ref_exists(repo: Path, ref: str) -> bool:
    rc, _ = _run_git(repo, ["rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"])
    return rc == 0


def _resolve_sha(repo: Path, ref: str) -> tuple[str, str]:
    rc, out = _run_git(repo, ["rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"])
    if rc != 0 or not out.strip():
        return "", ""
    full = out.strip()
    return full[:8], full


def detect_base_ref(repo: Path, configured_base: str | None = None) -> str:
    """Detect the default base branch (config > origin/HEAD > main/master > HEAD)."""
    if configured_base and _ref_exists(repo, configured_base):
        return configured_base

    rc, out = _run_git(repo, ["symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD"])
    if rc == 0 and out.strip() and _ref_exists(repo, out.strip()):
        return out.strip()

    for candidate in ("origin/main", "origin/master", "main", "master", "HEAD"):
        if _ref_exists(repo, candidate):
            return candidate
    return "HEAD"


def detect_latest_semver_tag(repo: Path) -> str | None:
    """Return the newest semver-like tag (or newest tag fallback), if any."""
    rc, out = _run_git(repo, ["tag", "--list", "--sort=-v:refname"])
    if rc != 0 or not out.strip():
        return None
    tags = [line.strip() for line in out.splitlines() if line.strip()]
    for tag in tags:
        if _SEMVER_RE.match(tag):
            return tag
    return tags[0] if tags else None


def _count_dirty_files(worktree_path: Path) -> int:
    rc, out = _run_git(worktree_path, ["status", "--porcelain"])
    if rc != 0:
        return 0
    return sum(1 for line in out.splitlines() if line.strip())


def list_worktrees(repo: Path) -> list[dict[str, Any]]:
    """Parse `git worktree list --porcelain` and collect dirty counts."""
    rc, out = _run_git(repo, ["worktree", "list", "--porcelain"])
    if rc != 0 or not out.strip():
        return []

    worktrees: list[dict[str, Any]] = []
    current: dict[str, Any] = {}

    def _flush() -> None:
        if not current.get("path"):
            return
        wt_path = Path(current["path"])
        current["dirty_count"] = _count_dirty_files(wt_path) if wt_path.exists() else 0
        worktrees.append(current.copy())

    for raw_line in out.splitlines():
        line = raw_line.strip()
        if not line:
            _flush()
            current = {}
            continue
        if line.startswith("worktree "):
            current["path"] = line[len("worktree "):].strip()
        elif line.startswith("HEAD "):
            current["head"] = line[len("HEAD "):].strip()
        elif line.startswith("branch "):
            ref = line[len("branch "):].strip()
            if ref.startswith("refs/heads/"):
                current["branch"] = ref[len("refs/heads/"):]
            else:
                current["branch"] = ref
        elif line == "bare":
            current["bare"] = True
        elif line == "detached":
            current["detached"] = True
    _flush()
    return worktrees


def _is_ancestor(repo: Path, ancestor_ref: str, descendant_ref: str) -> bool:
    if not ancestor_ref or not descendant_ref:
        return False
    rc, _ = _run_git(repo, ["merge-base", "--is-ancestor", ancestor_ref, descendant_ref])
    return rc == 0


def _ahead_behind(repo: Path, base_ref: str, target_ref: str) -> tuple[int, int]:
    rc, out = _run_git(repo, ["rev-list", "--left-right", "--count", f"{base_ref}...{target_ref}"])
    if rc != 0 or not out.strip():
        return 0, 0
    parts = out.strip().split()
    if len(parts) != 2:
        return 0, 0
    try:
        behind = int(parts[0])
        ahead = int(parts[1])
        return ahead, behind
    except ValueError:
        return 0, 0


def _merge_base(repo: Path, ref_a: str, ref_b: str) -> str:
    rc, out = _run_git(repo, ["merge-base", ref_a, ref_b])
    return out.strip()[:8] if rc == 0 and out.strip() else ""


def _commit_message(repo: Path, ref: str) -> str:
    rc, out = _run_git(repo, ["show", "-s", "--format=%B", ref])
    return out if rc == 0 else ""


def _commit_metadata(repo: Path, ref: str) -> dict[str, Any]:
    fmt = "%h%x1f%H%x1f%ct%x1f%cI%x1f%an%x1f%s"
    rc, out = _run_git(repo, ["show", "-s", f"--format={fmt}", ref])
    if rc != 0 or not out.strip():
        return {
            "sha": "",
            "full_sha": "",
            "committer_ts": 0,
            "committer_iso": "",
            "author": "",
            "subject": "",
        }
    parts = out.rstrip("\r\n").split("\x1f")
    if len(parts) < 6:
        parts.extend([""] * (6 - len(parts)))
    try:
        ts = int(parts[2])
    except ValueError:
        ts = 0
    return {
        "sha": parts[0],
        "full_sha": parts[1],
        "committer_ts": ts,
        "committer_iso": parts[3],
        "author": parts[4],
        "subject": parts[5],
    }


def _list_refs(repo: Path) -> list[dict[str, Any]]:
    fmt = "%(refname:short)%00%(refname)%00%(objectname:short)%00%(objectname)%00%(committerdate:unix)%00%(committerdate:iso-strict)%00%(authorname)%00%(upstream:short)%00%(subject)"
    rc, out = _run_git(
        repo,
        [
            "for-each-ref",
            "--sort=-committerdate",
            f"--format={fmt}",
            "refs/heads",
            "refs/remotes/origin",
        ],
    )
    if rc != 0 or not out.strip():
        return []

    refs: list[dict[str, Any]] = []
    for line in out.splitlines():
        if not line:
            continue
        parts = line.split("\x00")
        if len(parts) < 9:
            continue
        short_name, full_ref, sha, full_sha, ts_raw, iso, author, upstream, subject = parts[:9]
        if short_name == "origin/HEAD" or full_ref.endswith("/HEAD"):
            continue
        try:
            ts = int(ts_raw)
        except ValueError:
            ts = 0
        refs.append(
            {
                "name": short_name,
                "full_ref": full_ref,
                "is_remote": full_ref.startswith("refs/remotes/"),
                "sha": sha,
                "full_sha": full_sha,
                "committer_ts": ts,
                "committer_iso": iso,
                "author": author,
                "upstream": upstream,
                "subject": subject,
            }
        )
    return refs


def _sanitize_node_id(name: str) -> str:
    return re.sub(r"[^a-zA-Z0-9._/-]+", "-", name).strip("-") or "node"


def _compute_wave_progress(waves: list[dict[str, Any]]) -> int:
    if not waves:
        return 0
    total_items = sum(w.get("total", 0) for w in waves)
    if total_items > 0:
        done_items = sum(w.get("done", 0) for w in waves)
        return int(round((done_items / total_items) * 100))
    done_waves = sum(
        1 for w in waves if str(w.get("status", "")).lower() in ("done", "complete", "completed", "merged")
    )
    return int(round((done_waves / len(waves)) * 100))


def discover_repo_state(
    repo_path: str | Path = ".",
    *,
    progress_path: str | Path | None = None,
    config_path: str | Path | None = None,
    days: int = 14,
    max_branches: int = 40,
    prs_by_branch: dict[str, dict[str, Any]] | None = None,
    enable_github: bool = True,
) -> dict[str, Any]:
    """Discover full live Git + worktree + agent + verification + progress state."""
    root = resolve_repo_root(repo_path)
    resolved_prs = prs_by_branch if prs_by_branch is not None else (fetch_open_prs(root) if enable_github else {})
    cfg_file = resolve_config_path(root, config_path)
    config = load_json_file(cfg_file)
    prog_file = resolve_progress_path(root, progress_path)
    progress = load_progress(prog_file if prog_file.exists() else None)

    # Combine configured target roots with git config `*.targetRoot`.
    target_roots: list[Path] = discover_git_target_roots(root)
    raw_cfg_roots = config.get("target_roots")
    if isinstance(raw_cfg_roots, list):
        for r in raw_cfg_roots:
            if isinstance(r, str) and r.strip():
                p = Path(r).expanduser()
                if p not in target_roots:
                    target_roots.append(p)

    # Merge custom stream overlays: config streams first, then progress streams override.
    overlay_streams: dict[str, dict[str, Any]] = {}
    for src in (config.get("streams"), progress.get("streams")):
        for sid, entry in normalize_streams_map(src).items():
            merged_entry = dict(overlay_streams.get(sid, {}))
            merged_entry.update(entry)
            overlay_streams[sid] = merged_entry

    base_ref = detect_base_ref(root, configured_base=config.get("base_ref"))
    base_sha, base_full_sha = _resolve_sha(root, base_ref)
    latest_tag = detect_latest_semver_tag(root)

    rc_head, head_branch_out = _run_git(root, ["rev-parse", "--abbrev-ref", "HEAD"])
    head_ref = head_branch_out.strip() if rc_head == 0 and head_branch_out.strip() else "HEAD"
    head_sha, _ = _resolve_sha(root, "HEAD")

    worktrees = list_worktrees(root)
    wt_by_branch: dict[str, dict[str, Any]] = {}
    wt_by_head: dict[str, dict[str, Any]] = {}
    for wt in worktrees:
        if wt.get("branch"):
            wt_by_branch[wt["branch"]] = wt
            wt_by_branch[f"origin/{wt['branch']}"] = wt
        if wt.get("head"):
            wt_by_head[wt["head"]] = wt

    all_refs = _list_refs(root)

    # Deduplicate remote branches that already have a local branch of the same name.
    local_names = {r["name"] for r in all_refs if not r["is_remote"]}
    deduped_refs: list[dict[str, Any]] = []
    for ref in all_refs:
        if ref["is_remote"] and ref["name"].startswith("origin/"):
            short_local = ref["name"][len("origin/"):]
            if short_local in local_names and ref["name"] != base_ref:
                continue
        deduped_refs.append(ref)

    overlay_refs: set[str] = set()
    for entry in overlay_streams.values():
        if entry.get("ref"):
            overlay_refs.add(str(entry["ref"]))
        overlay_refs.add(str(entry["id"]))

    cutoff_ts = int(time.time()) - max(days, 0) * 86400 if days > 0 else 0

    selected_refs: list[dict[str, Any]] = []
    seen_names: set[str] = set()

    def _is_pinned(r: dict[str, Any]) -> bool:
        name = r["name"]
        return (
            name == base_ref
            or name == head_ref
            or name in wt_by_branch
            or name in overlay_refs
            or (name.startswith("origin/") and name[len("origin/"):] in overlay_refs)
            or match_pr_for_ref(name, resolved_prs) is not None
        )

    # Keep pinned refs first, then recent refs up to max_branches.
    for r in deduped_refs:
        if _is_pinned(r) and r["name"] not in seen_names:
            selected_refs.append(r)
            seen_names.add(r["name"])

    for r in deduped_refs:
        if len(selected_refs) >= max_branches:
            break
        if r["name"] in seen_names:
            continue
        if cutoff_ts and r["committer_ts"] < cutoff_ts:
            continue
        selected_refs.append(r)
        seen_names.add(r["name"])

    # If base_ref is HEAD (e.g. unborn/detached) or not in selected_refs, add synthetic base node.
    if base_ref not in seen_names and base_full_sha:
        meta = _commit_metadata(root, base_ref)
        selected_refs.insert(
            0,
            {
                "name": base_ref,
                "full_ref": base_ref,
                "is_remote": base_ref.startswith("origin/"),
                "sha": meta["sha"],
                "full_sha": meta["full_sha"],
                "committer_ts": meta["committer_ts"],
                "committer_iso": meta["committer_iso"],
                "author": meta["author"],
                "upstream": "",
                "subject": meta["subject"],
            },
        )
        seen_names.add(base_ref)

    # Build nodes from discovered git refs.
    nodes: list[dict[str, Any]] = []
    node_by_id: dict[str, dict[str, Any]] = {}
    node_by_ref: dict[str, dict[str, Any]] = {}
    consumed_overlays: set[str] = set()

    def _find_overlay(ref_name: str) -> tuple[str | None, dict[str, Any] | None]:
        for sid, entry in overlay_streams.items():
            if sid == ref_name or entry.get("ref") == ref_name:
                return sid, entry
            if ref_name.startswith("origin/"):
                short_name = ref_name[len("origin/"):]
                if sid == short_name or entry.get("ref") == short_name:
                    return sid, entry
        return None, None

    for r in selected_refs:
        ref_name = r["name"]
        ov_id, ov = _find_overlay(ref_name)
        if ov_id:
            consumed_overlays.add(ov_id)

        node_id = ov_id or _sanitize_node_id(ref_name)
        wt = wt_by_branch.get(ref_name) or wt_by_head.get(r["full_sha"])
        wt_path = wt["path"] if wt else None
        dirty_count = int(wt["dirty_count"]) if wt else 0

        is_base = ref_name == base_ref
        if is_base:
            ahead, behind = 0, 0
            merged_into_base = False
            mbase = r["sha"]
        else:
            ahead, behind = _ahead_behind(root, base_ref, ref_name)
            merged_into_base = _is_ancestor(root, ref_name, base_ref) and (
                ahead == 0 or r["full_sha"] == base_full_sha
            )
            mbase = _merge_base(root, base_ref, ref_name)

        commit_msg = _commit_message(root, r["full_sha"] or ref_name)
        agent_info = detect_agent(
            explicit=(ov.get("agent") if ov else None),
            worktree=wt_path,
            commit_message=commit_msg,
            branch=ref_name,
        )
        verify_info = inspect_worktree(wt_path, target_roots=target_roots)

        # Determine node kind.
        if ov and ov.get("kind"):
            kind = str(ov["kind"])
        elif is_base:
            kind = "base"
        elif _INTEGRATION_NAME_RE.match(ref_name):
            kind = "integration"
        else:
            kind = "branch"

        # Determine node status.
        if ov and ov.get("status"):
            status = str(ov["status"]).lower()
        elif is_base:
            status = "base"
        elif verify_info["status"] == "FAIL":
            status = "failed"
        elif verify_info["status"] == "RUNNING":
            status = "in_progress"
        elif merged_into_base:
            status = "merged"
        elif dirty_count > 0:
            status = "dirty"
        else:
            status = "active"

        pr_info = None if is_base else match_pr_for_ref(ref_name, resolved_prs)
        pr_fields = _build_pr_fields(pr_info, ov.get("pr") if ov else None)

        node: dict[str, Any] = {
            "id": node_id,
            "label": str((ov.get("label") if ov else None) or ref_name),
            "ref": ref_name,
            "sha": r["sha"],
            "full_sha": r["full_sha"],
            "subject": r["subject"],
            "author": r["author"],
            "committer_ts": r["committer_ts"],
            "committer_iso": r["committer_iso"],
            "kind": kind,
            "status": status,
            "ahead": ahead,
            "behind": behind,
            "merge_base": mbase,
            "merged": bool(merged_into_base or status == "merged"),
            "private": bool(ov.get("private", False)) if ov else False,
            "worktree": wt_path,
            "dirty_count": dirty_count,
            "agent": agent_info,
            "verify": verify_info,
            "note": str(ov.get("note", "")) if ov else "",
            **pr_fields,
            "parents": list(ov.get("parents", [])) if ov and isinstance(ov.get("parents"), list) else [],
            "target": str(ov["target"]) if ov and ov.get("target") else None,
            "lane": ov.get("lane") if ov and isinstance(ov.get("lane"), int) else None,
            "is_head": ref_name == head_ref,
        }
        nodes.append(node)
        node_by_id[node_id] = node
        node_by_ref[ref_name] = node

    # Add detached worktrees not already represented.
    for idx, wt in enumerate(worktrees):
        if wt.get("detached") and wt.get("head") and not any(n["worktree"] == wt["path"] for n in nodes):
            wt_sha = wt["head"]
            meta = _commit_metadata(root, wt_sha)
            node_id = f"detached-{idx + 1}"
            wt_path = wt["path"]
            commit_msg = _commit_message(root, wt_sha)
            verify_info = inspect_worktree(wt_path, target_roots=target_roots)
            ahead, behind = _ahead_behind(root, base_ref, wt_sha)
            node = {
                "id": node_id,
                "label": Path(wt_path).name,
                "ref": f"detached@{meta['sha']}",
                "sha": meta["sha"],
                "full_sha": meta["full_sha"],
                "subject": meta["subject"],
                "author": meta["author"],
                "committer_ts": meta["committer_ts"],
                "committer_iso": meta["committer_iso"],
                "kind": "branch",
                "status": "dirty" if wt.get("dirty_count", 0) > 0 else "active",
                "ahead": ahead,
                "behind": behind,
                "merge_base": _merge_base(root, base_ref, wt_sha),
                "merged": _is_ancestor(root, wt_sha, base_ref),
                "private": False,
                "worktree": wt_path,
                "dirty_count": int(wt.get("dirty_count", 0)),
                "agent": detect_agent(worktree=wt_path, commit_message=commit_msg),
                "verify": verify_info,
                "note": "Detached HEAD worktree",
                **_build_pr_fields(None, None),
                "parents": [],
                "target": None,
                "lane": None,
                "is_head": wt_path == str(root),
            }
            nodes.append(node)
            node_by_id[node_id] = node

    # Add virtual/configured overlay streams that do not yet have a matching git branch.
    for sid, ov in overlay_streams.items():
        if sid in consumed_overlays:
            continue
        ref_name = str(ov.get("ref") or "")
        meta = _commit_metadata(root, ref_name) if ref_name and _ref_exists(root, ref_name) else {}
        wt_path = str(ov["worktree"]) if ov.get("worktree") else None
        verify_info = inspect_worktree(wt_path, target_roots=target_roots)
        st = str(ov.get("status") or "pending").lower()
        pr_info = match_pr_for_ref(ref_name, resolved_prs) if ref_name else None
        pr_fields = _build_pr_fields(pr_info, ov.get("pr"))
        node = {
            "id": sid,
            "label": str(ov.get("label") or ref_name or sid),
            "ref": ref_name or sid,
            "sha": meta.get("sha", ""),
            "full_sha": meta.get("full_sha", ""),
            "subject": meta.get("subject", ""),
            "author": meta.get("author", ""),
            "committer_ts": meta.get("committer_ts", 0),
            "committer_iso": meta.get("committer_iso", ""),
            "kind": str(ov.get("kind") or "stream"),
            "status": st,
            "ahead": 0,
            "behind": 0,
            "merge_base": "",
            "merged": st in ("merged", "done"),
            "private": bool(ov.get("private", False)),
            "worktree": wt_path,
            "dirty_count": 0,
            "agent": detect_agent(explicit=ov.get("agent"), worktree=wt_path, branch=ref_name),
            "verify": verify_info,
            "note": str(ov.get("note", "")),
            **pr_fields,
            "parents": list(ov.get("parents", [])) if isinstance(ov.get("parents"), list) else [],
            "target": str(ov["target"]) if ov.get("target") else None,
            "lane": ov.get("lane") if isinstance(ov.get("lane"), int) else None,
            "is_head": False,
        }
        nodes.append(node)
        node_by_id[sid] = node
        if ref_name:
            node_by_ref[ref_name] = node

    # Detect integration targets automatically (branches containing >=2 distinct non-base nodes).
    base_node = node_by_ref.get(base_ref) or (nodes[0] if nodes else None)
    base_node_id = base_node["id"] if base_node else ""

    non_base_with_sha = [n for n in nodes if n["id"] != base_node_id and n["full_sha"]]
    if len(non_base_with_sha) <= 45:
        for cand in non_base_with_sha:
            if cand["kind"] == "integration":
                continue
            absorbed = 0
            for other in non_base_with_sha:
                if other["id"] == cand["id"] or other["full_sha"] == cand["full_sha"]:
                    continue
                if other["ahead"] > 0 and _is_ancestor(root, other["full_sha"], cand["full_sha"]):
                    absorbed += 1
            if absorbed >= 2:
                cand["kind"] = "integration"

    # Build DAG edges cleanly (deduplicated).
    edges: list[dict[str, Any]] = []
    seen_edges: set[tuple[str, str]] = set()

    def _add_edge(src: str, dst: str, kind: str, merged: bool) -> None:
        if not src or not dst or src == dst:
            return
        if src not in node_by_id or dst not in node_by_id:
            return
        key = (src, dst)
        if key in seen_edges:
            return
        seen_edges.add(key)
        edges.append({"from": src, "to": dst, "kind": kind, "merged": bool(merged)})

    integration_nodes = [n for n in nodes if n["kind"] == "integration" and n["id"] != base_node_id]

    for node in nodes:
        nid = node["id"]
        if nid == base_node_id:
            continue

        # 1. Explicit parents from config/progress overlay.
        explicit_parents = [p for p in node["parents"] if p in node_by_id]
        for parent_id in explicit_parents:
            p_node = node_by_id[parent_id]
            is_m = False
            if node["full_sha"] and p_node["full_sha"]:
                is_m = _is_ancestor(root, p_node["full_sha"], node["full_sha"])
            else:
                is_m = node["merged"]
            _add_edge(parent_id, nid, "parent", is_m)

        # 2. If no explicit parent, link from base_node (or integration parent if appropriate).
        if not explicit_parents and base_node_id:
            _add_edge(base_node_id, nid, "base", True)

        # 3. Explicit target edge (e.g. feature branch -> integration/release/base).
        if node["target"] and node["target"] in node_by_id:
            t_node = node_by_id[node["target"]]
            merged_into_target = False
            if node["full_sha"] and t_node["full_sha"]:
                merged_into_target = _is_ancestor(root, node["full_sha"], t_node["full_sha"])
            else:
                merged_into_target = node["merged"]
            if merged_into_target:
                node["merged"] = True
            _add_edge(nid, node["target"], "target", merged_into_target)
        elif node["kind"] != "integration":
            # Auto-detect if this branch has been merged into an integration target.
            linked_integration = False
            for integ in integration_nodes:
                if integ["id"] == nid or not node["full_sha"] or not integ["full_sha"]:
                    continue
                if node["full_sha"] != integ["full_sha"] and _is_ancestor(
                    root, node["full_sha"], integ["full_sha"]
                ):
                    _add_edge(nid, integ["id"], "merge", True)
                    node["merged"] = True
                    linked_integration = True
            # Or show merged edge back to base if merged into base (skipping reverse of base->nid).
            if not linked_integration and node["merged"] and base_node_id:
                # Mark base->nid edge as merged already; no cycle edge needed.
                pass

    for node in nodes:
        node["merge_readiness"] = compute_merge_readiness(node)

    # Aggregate active agents summary.
    agent_counts: dict[str, dict[str, Any]] = {}
    for node in nodes:
        ag = node.get("agent")
        if not ag:
            continue
        aid = ag["id"]
        if aid not in agent_counts:
            agent_counts[aid] = {
                "id": aid,
                "label": ag["label"],
                "badge": ag["badge"],
                "color": ag["color"],
                "count": 0,
            }
        agent_counts[aid]["count"] += 1

    waves = progress.get("waves", [])
    hosts = progress.get("hosts", [])
    decisions = progress.get("decisions", [])
    title = (
        str(progress.get("title") or "")
        or str(config.get("title") or "")
        or root.name
    )

    # Sort nodes: base first, then open PRs (ready before draft), then other open streams, then merged.
    def _node_sort_key(n: dict[str, Any]) -> tuple[int, int, int, str]:
        if n["kind"] == "base":
            bucket = 0
        elif n.get("pr_open") or (n.get("has_pr") and not n["merged"]):
            bucket = 1
        elif not n["merged"]:
            bucket = 2
        else:
            bucket = 3
        draft_rank = 1 if n.get("pr_draft") else 0
        return (bucket, draft_rank, -(n.get("committer_ts") or 0), str(n.get("id") or ""))

    nodes.sort(key=_node_sort_key)

    open_pr_nodes = [n for n in nodes if n.get("pr_open") or (n.get("has_pr") and not n["merged"])]
    stats = {
        "total_nodes": len(nodes),
        "active_nodes": sum(1 for n in nodes if n["kind"] != "base" and not n["merged"]),
        "merged_nodes": sum(1 for n in nodes if n["merged"]),
        "open_prs": len(open_pr_nodes),
        "draft_prs": sum(1 for n in open_pr_nodes if n.get("pr_draft")),
        "conflict_prs": sum(1 for n in open_pr_nodes if n.get("pr_conflict")),
        "dirty_worktrees": sum(1 for n in nodes if n["dirty_count"] > 0),
        "verify_pass": sum(1 for n in nodes if n["verify"]["status"] == "PASS"),
        "verify_fail": sum(1 for n in nodes if n["verify"]["status"] == "FAIL"),
        "verify_running": sum(1 for n in nodes if n["verify"]["status"] == "RUNNING"),
        "private_nodes": sum(1 for n in nodes if n["private"]),
        "wave_progress_pct": _compute_wave_progress(waves),
    }

    return {
        "schema_version": 1,
        "generated_at": utc_now_iso(),
        "title": title,
        "summary": str(progress.get("summary") or ""),
        "private_label": str(config.get("private_label") or "Private Track"),
        "repo": {
            "name": root.name,
            "root": str(root),
            "head_ref": head_ref,
            "head_sha": head_sha,
            "base_ref": base_ref,
            "base_sha": base_sha,
            "latest_tag": latest_tag,
            "worktree_count": len(worktrees),
            "branch_count": len(all_refs),
        },
        "nodes": nodes,
        "edges": edges,
        "waves": waves,
        "hosts": hosts,
        "decisions": decisions,
        "agents_summary": sorted(agent_counts.values(), key=lambda a: (-a["count"], a["id"])),
        "stats": stats,
        "progress_file": str(prog_file) if prog_file.exists() else None,
        "config_file": str(cfg_file) if cfg_file else None,
    }
