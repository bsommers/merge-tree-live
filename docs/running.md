# Running & Configuration Reference

## Prerequisites

- **Python**: `3.10` or newer (tested on `3.10`, `3.11`, `3.12`, `3.13`)
- **Git**: Any modern `git` binary in `PATH` supporting `git worktree list --porcelain` and `git for-each-ref`
- **Dependencies**: None (`dependencies = []` in `pyproject.toml`)

---

## Installation Options

### 1. Isolated CLI via `uv` or `pipx` (Recommended)

```bash
uv tool install /path/to/merge-tree-live
# or
pipx install /path/to/merge-tree-live
```

### 2. Editable Local Install via `pip`

```bash
pip install -e /path/to/merge-tree-live
```

### 3. Direct Execution Without Installing

```bash
PYTHONPATH=/path/to/merge-tree-live/src python3 -m merge_tree_live --repo /path/to/acme-app
```

Or create a lightweight wrapper script in `~/.local/bin/merge-tree-live`:

```bash
#!/usr/bin/env bash
exec env PYTHONPATH=/path/to/merge-tree-live/src python3 -m merge_tree_live "$@"
```

---

## CLI Reference

When the first argument is not a recognized subcommand (`serve`, `snapshot`, `init-progress`, `set-stream`, `set-wave`) or `-h`/`--help`/`-V`/`--version`, `merge-tree-live` automatically prepends `serve`.

### Global Options

- `-h`, `--help` — Show help message and exit
- `-V`, `--version` — Print `merge-tree-live 0.1.0` and exit

### `serve` (Default Subcommand)

Starts the loopback `ThreadingHTTPServer` dashboard.

| Flag | Default | Description |
|---|---|---|
| `--repo PATH` | `.` | Path to the target Git repository (or any directory inside a worktree) |
| `--host HOST` | `127.0.0.1` | Interface to bind |
| `--port PORT` | `8765` | TCP port to bind (`0` selects an ephemeral port) |
| `--interval SECS` | `2.5` | Initial browser auto-refresh interval in seconds (clamped to `>= 0.5s`) |
| `--progress PATH` | auto | Explicit path to progress JSON file |
| `--config PATH` | auto | Explicit path to `.merge-tree-live.json` config file |
| `--days N` | `14` | Include non-pinned branches with commits within the last `N` days (`0` disables cutoff) |
| `--max-branches N` | `40` | Maximum number of branches to include in the graph |
| `--no-open` | `false` | Do not open a web browser automatically on startup |
| `--no-github` | `false` | Disable non-blocking background GitHub PR discovery via `gh` |

### `snapshot`

Prints a one-shot repository state report to stdout and exits.

| Flag | Default | Description |
|---|---|---|
| `--repo PATH` | `.` | Path to Git repository |
| `--progress PATH` | auto | Explicit progress JSON path |
| `--config PATH` | auto | Explicit config JSON path |
| `--days N` | `14` | Recency window in days for non-pinned branches |
| `--max-branches N` | `40` | Maximum branches to include |
| `--json` | `false` | Emit full `schema_version: 1` JSON instead of text table |
| `--no-github` | `false` | Disable GitHub PR discovery via `gh` |

### `init-progress`

Creates a fresh `.merge-tree-progress.json` atomically.

| Flag | Default | Description |
|---|---|---|
| `--repo PATH` | `.` | Path to Git repository |
| `--progress PATH` | `<repo>/.merge-tree-progress.json` | Target progress JSON file path |
| `--title TEXT` | `"Merge Tree Live"` | Optional dashboard title |
| `--force` | `false` | Overwrite an existing progress file (otherwise exits with code `1`) |

### `set-stream`

Atomically upserts a stream entry into the progress JSON and prints the resulting entry as JSON.

| Flag | Required | Description |
|---|---|---|
| `--repo PATH` | No (`.`) | Path to Git repository |
| `--progress PATH` | No (auto) | Target progress JSON file path |
| `--id ID` | **Yes** | Unique stream identifier (matches branch name or virtual stream ID) |
| `--status STATUS` | No | Stream status (e.g. `active`, `in_progress`, `dirty`, `merged`, `blocked`, `failed`, `pending`) |
| `--agent AGENT` | No | Assigned agent (`agy`, `claude`, `codex`, `cursor`, `grok`, `opencode`, `pi`, `aider`, `windsurf`, `copilot`, or custom) |
| `--note TEXT` | No | Freeform status note displayed in the inspector and matrix |
| `--ref REF` | No | Git ref/branch associated with this stream |
| `--label TEXT` | No | Human-friendly display label |
| `--pr PR` | No | Associated PR number or URL |
| `--target NODE_ID` | No | Target merge node ID (draws edge to target) |
| `--parent NODE_ID` | No | Parent node ID (repeatable: `--parent a --parent b`) |
| `--private` / `--public` | No | Mutually exclusive flags marking the stream as private or public track |

### `set-wave`

Atomically upserts a wave and/or an item within that wave in the progress JSON and prints the updated wave as JSON.

| Flag | Required | Description |
|---|---|---|
| `--repo PATH` | No (`.`) | Path to Git repository |
| `--progress PATH` | No (auto) | Target progress JSON file path |
| `--wave TITLE` | **Yes** | Wave title (matched/created by exact string) |
| `--wave-status STATUS` | No | Overall wave status (defaults to `in_progress` on creation) |
| `--item NAME` | No | Wave item name to upsert |
| `--item-status STATUS` | No | Item status (`done`, `merged`, `pass`, `passed`, `complete`, `completed` count toward wave completion %) |
| `--detail TEXT` | No | Detail text shown alongside the item |

---

## Environment Variables & Git Config

| Variable / Setting | Purpose |
|---|---|
| `CARGO_TARGET_DIR` | Checked by `verify_watch.py` for `<CARGO_TARGET_DIR>/<worktree_name>/verify` and `<CARGO_TARGET_DIR>/verify` |
| `git config <section>.targetRoot` | Read via `git config --get-regexp \.targetRoot$` to locate external shared build/verify roots automatically |

---

## Configuration Schema (`.merge-tree-live.json`)

Optional repository manifest resolved from `--config` or `<repo_root>/.merge-tree-live.json`:

```json
{
  "title": "acme-app Integration",
  "base_ref": "main",
  "private_label": "Security Track",
  "target_roots": [
    "/var/cache/acme-targets"
  ],
  "streams": {
    "feature/auth": {
      "ref": "feature/auth",
      "label": "Auth Service",
      "agent": "codex",
      "status": "in_progress",
      "target": "integ/v1.2",
      "note": "Rotating signing keys",
      "pr": "#42",
      "private": false,
      "lane": 1
    },
    "sec/patch-1": {
      "ref": "sec/patch-1",
      "label": "Token Hardening",
      "agent": "claude",
      "private": true,
      "parents": ["main"],
      "target": "main"
    }
  }
}
```

- `streams` accepts either a dict keyed by stream ID or a list of objects with `id` / `ref`.
- Optional per-stream fields: `id`, `ref`, `label`, `kind`, `status`, `agent`, `note`, `pr`, `private` (bool), `parents` (`list[str]`), `target` (`str`), `lane` (`int`), `worktree` (`str`).

---

## Progress Schema (`.merge-tree-progress.json`)

Resolved from `--progress`, `<repo_root>/.merge-tree-progress.json`, or legacy `<repo_root>/.harmonize-progress.json`. Progress `streams` override matching stream IDs in `.merge-tree-live.json`.

```json
{
  "schema_version": 1,
  "updated_at": "2026-01-15T12:00:00+00:00",
  "title": "Release v1.2 Swarm",
  "summary": "Parallel feature integration",
  "streams": {
    "feature/auth": {
      "id": "feature/auth",
      "ref": "feature/auth",
      "status": "in_progress",
      "agent": "codex",
      "note": "Unit tests green",
      "updated_at": "2026-01-15T12:00:00+00:00"
    }
  },
  "waves": [
    {
      "title": "Wave 1: Core API",
      "status": "in_progress",
      "items": [
        { "name": "Auth endpoints", "status": "done", "detail": "PR #42" },
        { "name": "Rate limiter", "status": "in_progress", "detail": "Redis mock" }
      ]
    }
  ],
  "hosts": [
    { "name": "runner-linux-1", "role": "ci", "status": "active", "note": "x86_64" }
  ],
  "decisions": [
    { "title": "Squash feature merges", "summary": "Keep main linear", "status": "recorded", "date": "2026-01-15" }
  ],
  "agents": []
}
```

---

## Verification Conventions (`verify_watch.py`)

For each node with a `worktree` directory, `verify_watch.py` inspects verification state in priority order:

1. **JSON File**: `<worktree>/.merge-tree-verify.json`
   ```json
   {
     "status": "PASS",
     "summary": "All 3 stages passed",
     "updated_at": "2026-01-15T12:00:00+00:00",
     "stages": [
       { "name": "lint", "status": "PASS", "secs": 1.2 },
       { "name": "unit", "status": "PASS", "secs": 4.8 }
     ]
   }
   ```
2. **Verify Directories** (checked in order: `.verify`, `target/verify`, `$CARGO_TARGET_DIR/<wt>/verify`, `$CARGO_TARGET_DIR/verify`, `<targetRoot>/<wt>/verify`, `<targetRoot>/verify`):
   - `STATUS`: first line/token (`PASS`, `FAIL`, `RUNNING`, `SKIP`, `IDLE`).
   - `summary.tsv`: tab- or whitespace-separated `stage`, `status`, optional `secs` (`2.1` or `2.1s`).
   - `<stage>/status`: first token overrides/adds stage status.
   - `<stage>/log`: if present without `<stage>/status`, marks that stage as `RUNNING` (which takes precedence over an older `STATUS` file).

---

## HTTP API Reference

| Method & Path | Content-Type | Description |
|---|---|---|
| `GET /` or `GET /index.html` | `text/html; charset=utf-8` | Standalone interactive HTML/CSS/SVG/JS dashboard |
| `GET /api/state` | `application/json; charset=utf-8` | Current repository state JSON (served from `LiveStateCache` if `< 0.5s` old) |
| `GET /api/refresh` | `application/json; charset=utf-8` | Forces immediate re-discovery and returns fresh state JSON |
| `POST /api/refresh` | `application/json; charset=utf-8` | Forces immediate re-discovery and returns fresh state JSON |
| `GET /api/health` | `application/json; charset=utf-8` | Returns `{"ok": true, "version": "0.1.0", "repo": "<name>", "updated_at": "<iso>"}` |

Unknown paths return `404` JSON `{"error": "Not found", "path": "..."}`; non-`/api/refresh` `POST` requests return `405`.

---

## Open-Branch Focus & GitHub PR Discovery

- **Default View Pills**: The dashboard starts in **`Open Only`** mode (hiding already-merged branches while keeping the base branch, latest tag, open/unmerged branches, integration targets, and active streams visible). Switch anytime to **`PRs Only`** or **`All (+N merged)`**.
- **Background GitHub PR Discovery**: When `gh` is installed and the repository has a remote, the server queries `gh pr list --state open --limit 100` in a non-blocking background daemon thread with a 60s TTL cache (so `/api/state` never blocks). If `gh` is missing, offline, or the repo is not hosted on GitHub, discovery silently no-ops. Pass `--no-github` to disable it explicitly.
- **PR Emphasis**: Branches matching an open PR (`branch` or `origin/branch`) sort to the top lanes in the DAG and top rows in the matrix, highlighted with a prominent `PR #N` badge, accent border, clickable PR link, PR title in hover/inspector, and `DRAFT` / `CONFLICT` badges when applicable.

---

## Interactive DAG Controls & Shortcuts

The Merge DAG panel renders inside a responsive SVG viewport (`<g id="dag-viewport">`) that preserves your pan, zoom camera, and manually dragged node positions across live auto-refresh polls (auto-fitting once on initial load, or on every poll only when **Auto-fit** is enabled).

### Graph Layouts

Select from five standard layouts in the DAG toolbar dropdown (switching layouts clears pinned positions and smoothly fits the graph to view):

| Layout | Value | Description |
|---|---|---|
| **Layered (L→R)** *(default)* | `layered-lr` | Left-to-right topological columns with horizontal Bézier edges |
| **Layered (T→B)** | `layered-tb` | Top-to-bottom hierarchical rows with vertical Bézier edges |
| **Force-Directed** | `force` | Deterministic seeded spring/repulsion layout (stable across auto-refreshes, non-overlapping spacing) |
| **Radial** | `radial` | Concentric depth rings radiating outward from base/root |
| **Swimlanes** | `lanes` | Horizontal category bands (`Baseline`, `Open PRs`, `Open Branches`, `Integration Targets`, `Private Zone`) |

### Controls & Gestures

| Control / Gesture | Action |
|---|---|
| Layout dropdown | Switch between `layered-lr`, `layered-tb`, `force`, `radial`, and `lanes` (clears unpinned drags, preserves locked board pins) |
| Drag unpinned node card (4px threshold) | Move node in graph coordinates with live edge redraw; dragged position persists across auto-refreshes (normal clicks still select and highlight dependency path) |
| Card pin icon / `Pin to board` / `p` key | Lock a node's `(x, y)` coordinates onto the board (`localStorage` keyed by repo); locked nodes resist layout switches, auto-refreshes, and accidental drags |
| `Pinned` bookmark chips / `Center / Home` | Smoothly pan & zoom the camera back onto the pinned node, select it, and highlight its full dependency path |
| `Reset layout` button | Clear unpinned dragged positions and smoothly refit the active layout (keeps locked board pins intact) |
| `Unpin all` button | Unlock all board-pinned nodes for the current repo and refit the layout |
| `−` / `+` buttons or Mouse Wheel | Smooth pointer-centered zoom (`0.15x` to `4.0x`) |
| Click & Drag background (4px threshold) | Pan the DAG canvas without interfering with node drags or clicks |
| Two-finger Pinch | Touch pinch-zoom and pan |
| `Fit` button or Double-click empty canvas | Fit entire DAG bounding box into view with padding |
| `1:1` button | Reset zoom to `100%` and recenter |
| `Auto-fit` toggle | Off by default after first fit; enable to re-fit automatically on each refresh |
| `Expand` / `Exit` button | Toggle full-viewport (`100vh`) DAG mode |
| Focused keyboard shortcuts | `+`/`=` zoom in, `-` zoom out, `0` reset 1:1, `f` fit, `p` pin/unpin selected node, Arrow keys pan (`Shift` faster), `Esc` exit fullscreen / close inspector |

---

## Exit Codes

| Code | Meaning |
|---|---|
| `0` | Success (or clean `Ctrl+C` shutdown of `serve`) |
| `1` | `init-progress` refused to overwrite an existing progress file without `--force` |
| `2` | Invalid CLI arguments (`argparse` error) |
