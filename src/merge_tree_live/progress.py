"""Atomic JSON progress & optional config store for merge-tree-live."""

from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import tempfile
from typing import Any

DEFAULT_PROGRESS_FILENAME = ".merge-tree-progress.json"
LEGACY_PROGRESS_FILENAME = ".harmonize-progress.json"
DEFAULT_CONFIG_FILENAME = ".merge-tree-live.json"


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).isoformat()


def default_progress_schema(title: str | None = None) -> dict[str, Any]:
    """Return a fresh progress document conforming to the canonical schema."""
    return {
        "schema_version": 1,
        "updated_at": utc_now_iso(),
        "title": title or "Merge Tree Live",
        "summary": "",
        "streams": {},
        "waves": [],
        "hosts": [],
        "decisions": [],
        "agents": [],
    }


def resolve_progress_path(repo_root: Path, explicit: str | Path | None = None) -> Path:
    """Resolve progress file path, supporting legacy `.harmonize-progress.json` fallback."""
    if explicit:
        return Path(explicit).expanduser().resolve()
    primary = repo_root / DEFAULT_PROGRESS_FILENAME
    if primary.exists():
        return primary
    legacy = repo_root / LEGACY_PROGRESS_FILENAME
    if legacy.exists():
        return legacy
    return primary


def resolve_config_path(repo_root: Path, explicit: str | Path | None = None) -> Path | None:
    """Resolve optional `.merge-tree-live.json` config path if present."""
    if explicit:
        p = Path(explicit).expanduser().resolve()
        return p if p.exists() else None
    default = repo_root / DEFAULT_CONFIG_FILENAME
    return default if default.exists() else None


def load_json_file(path: Path | None) -> dict[str, Any]:
    """Read a JSON object from disk, returning empty dict on missing or invalid JSON."""
    if path is None or not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_json_atomic(path: Path, data: dict[str, Any]) -> Path:
    """Atomically write JSON via temp file in the same directory + `os.replace`."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, indent=2, sort_keys=False) + "\n"
    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{path.name}.",
        suffix=".tmp",
        dir=str(path.parent),
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(payload)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_path, path)
    except Exception:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise
    return path


def normalize_streams_map(raw_streams: Any) -> dict[str, dict[str, Any]]:
    """Normalize `streams` from either dict `{id: {...}}` or list `[{id: ...}]` format."""
    result: dict[str, dict[str, Any]] = {}
    if isinstance(raw_streams, dict):
        for key, val in raw_streams.items():
            if isinstance(val, dict):
                entry = dict(val)
                entry.setdefault("id", str(key))
                result[str(key)] = entry
    elif isinstance(raw_streams, list):
        for idx, item in enumerate(raw_streams):
            if not isinstance(item, dict):
                continue
            sid = str(item.get("id") or item.get("ref") or f"stream-{idx + 1}")
            entry = dict(item)
            entry["id"] = sid
            result[sid] = entry
    return result


def normalize_waves(raw_waves: Any) -> list[dict[str, Any]]:
    """Normalize `waves` list (compatible with `.harmonize-progress.json`)."""
    if not isinstance(raw_waves, list):
        return []
    waves: list[dict[str, Any]] = []
    for idx, w in enumerate(raw_waves):
        if not isinstance(w, dict):
            continue
        title = str(w.get("title") or w.get("name") or f"Wave {idx + 1}")
        status = str(w.get("status") or "pending").lower()
        raw_items = w.get("items") if isinstance(w.get("items"), list) else w.get("tasks")
        items: list[dict[str, Any]] = []
        if isinstance(raw_items, list):
            for it in raw_items:
                if isinstance(it, dict):
                    items.append(
                        {
                            "name": str(it.get("name") or it.get("title") or it.get("id") or "item"),
                            "status": str(it.get("status") or "pending").lower(),
                            "detail": str(it.get("detail") or it.get("note") or ""),
                        }
                    )
                elif isinstance(it, str):
                    items.append({"name": it, "status": "pending", "detail": ""})
        done_count = sum(1 for i in items if i["status"] in ("done", "merged", "pass", "passed", "complete", "completed"))
        total_count = len(items)
        waves.append(
            {
                "title": title,
                "status": status,
                "items": items,
                "done": done_count,
                "total": total_count,
            }
        )
    return waves


def normalize_hosts(raw_hosts: Any) -> list[dict[str, Any]]:
    """Normalize optional `hosts` list or dict."""
    hosts: list[dict[str, Any]] = []
    if isinstance(raw_hosts, dict):
        for name, val in raw_hosts.items():
            if isinstance(val, dict):
                entry = dict(val)
                entry.setdefault("name", str(name))
                hosts.append(entry)
            else:
                hosts.append({"name": str(name), "status": str(val)})
    elif isinstance(raw_hosts, list):
        for item in raw_hosts:
            if isinstance(item, dict):
                entry = dict(item)
                entry.setdefault("name", str(entry.get("host") or entry.get("id") or "host"))
                hosts.append(entry)
            elif isinstance(item, str):
                hosts.append({"name": item, "status": "unknown"})
    return hosts


def normalize_decisions(raw_decisions: Any) -> list[dict[str, Any]]:
    """Normalize optional `decisions` list of strings or dicts."""
    if not isinstance(raw_decisions, list):
        return []
    out: list[dict[str, Any]] = []
    for item in raw_decisions:
        if isinstance(item, dict):
            out.append(
                {
                    "title": str(item.get("title") or item.get("topic") or item.get("id") or "Decision"),
                    "summary": str(item.get("summary") or item.get("decision") or item.get("detail") or ""),
                    "status": str(item.get("status") or "recorded"),
                    "date": str(item.get("date") or item.get("at") or ""),
                }
            )
        elif isinstance(item, str) and item.strip():
            out.append({"title": item.strip(), "summary": "", "status": "recorded", "date": ""})
    return out


def load_progress(path: Path | None) -> dict[str, Any]:
    """Load and normalize progress JSON, preserving compatibility with legacy files."""
    raw = load_json_file(path)
    if not raw:
        return {}
    return {
        "schema_version": raw.get("schema_version", 1),
        "updated_at": raw.get("updated_at") or "",
        "title": raw.get("title") or "",
        "summary": raw.get("summary") or "",
        "streams": normalize_streams_map(raw.get("streams")),
        "waves": normalize_waves(raw.get("waves")),
        "hosts": normalize_hosts(raw.get("hosts")),
        "decisions": normalize_decisions(raw.get("decisions")),
        "agents": raw.get("agents") if isinstance(raw.get("agents"), (list, dict)) else [],
        "raw": raw,
    }


def init_progress(path: Path, *, force: bool = False, title: str | None = None) -> Path:
    """Create a fresh `.merge-tree-progress.json` file atomically."""
    path = Path(path)
    if path.exists() and not force:
        raise FileExistsError(f"Progress file already exists: {path} (use --force to overwrite)")
    doc = default_progress_schema(title=title)
    return save_json_atomic(path, doc)


def update_stream(
    path: Path,
    stream_id: str,
    *,
    status: str | None = None,
    agent: str | None = None,
    note: str | None = None,
    ref: str | None = None,
    label: str | None = None,
    private: bool | None = None,
    parents: list[str] | None = None,
    target: str | None = None,
    pr: str | None = None,
) -> dict[str, Any]:
    """Atomically upsert a stream entry in the progress file."""
    path = Path(path)
    doc = load_json_file(path) or default_progress_schema()
    streams = normalize_streams_map(doc.get("streams"))

    entry = dict(streams.get(stream_id, {"id": stream_id}))
    entry["id"] = stream_id
    if status is not None:
        entry["status"] = status
    if agent is not None:
        entry["agent"] = agent
    if note is not None:
        entry["note"] = note
    if ref is not None:
        entry["ref"] = ref
    if label is not None:
        entry["label"] = label
    if private is not None:
        entry["private"] = bool(private)
    if parents is not None:
        entry["parents"] = list(parents)
    if target is not None:
        entry["target"] = target
    if pr is not None:
        entry["pr"] = pr
    entry["updated_at"] = utc_now_iso()

    streams[stream_id] = entry
    doc["streams"] = streams
    doc["updated_at"] = utc_now_iso()
    save_json_atomic(path, doc)
    return entry


def update_wave(
    path: Path,
    wave_title: str,
    *,
    wave_status: str | None = None,
    item_name: str | None = None,
    item_status: str | None = None,
    detail: str | None = None,
) -> dict[str, Any]:
    """Atomically upsert a wave and/or an item within that wave."""
    path = Path(path)
    doc = load_json_file(path) or default_progress_schema()
    raw_waves = doc.get("waves")
    if not isinstance(raw_waves, list):
        raw_waves = []

    target_wave: dict[str, Any] | None = None
    for w in raw_waves:
        if isinstance(w, dict) and str(w.get("title") or w.get("name") or "") == wave_title:
            target_wave = w
            break

    if target_wave is None:
        target_wave = {
            "title": wave_title,
            "status": wave_status or "in_progress",
            "items": [],
        }
        raw_waves.append(target_wave)
    else:
        target_wave.setdefault("title", wave_title)
        if wave_status is not None:
            target_wave["status"] = wave_status

    items = target_wave.get("items")
    if not isinstance(items, list):
        items = []
        target_wave["items"] = items

    if item_name is not None:
        found_item: dict[str, Any] | None = None
        for it in items:
            if isinstance(it, dict) and str(it.get("name") or "") == item_name:
                found_item = it
                break
        if found_item is None:
            found_item = {
                "name": item_name,
                "status": item_status or "pending",
                "detail": detail or "",
            }
            items.append(found_item)
        else:
            if item_status is not None:
                found_item["status"] = item_status
            if detail is not None:
                found_item["detail"] = detail

    doc["waves"] = raw_waves
    doc["updated_at"] = utc_now_iso()
    save_json_atomic(path, doc)
    return target_wave
