# merge-tree-live

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776ab.svg)](https://www.python.org/downloads/)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-22c55e.svg)](LICENSE)
[![Zero Dependencies](https://img.shields.io/badge/dependencies-zero%20(stdlib%20only)-38bdf8.svg)](pyproject.toml)

**A live, zero-dependency Git branch, worktree, and merge-DAG dashboard built for parallel multi-agent AI coding workflows.**

When multiple AI coding agents and human developers work concurrently across isolated Git branches and worktrees, `git branch -vv` and `git worktree list` quickly lose the big picture. `merge-tree-live` inspects any Git repository via read-only CLI queries, passively detects which AI agent owns each branch or worktree, watches local verification outputs, overlays optional atomic progress manifests, and serves a real-time interactive SVG DAG dashboard over `127.0.0.1` using only the Python standard library.

---

## Core Features

- **Zero Runtime Dependencies**: Pure Python 3.10+ standard library (`http.server`, `subprocess`, `json`, `tempfile`). No Node.js, no npm build step, no `pip` dependency tree.
- **Zero-Config Git Discovery**: Automatically discovers local and remote branches, active `git worktree` checkouts, dirty file counts, ahead/behind deltas, merge bases, SemVer tags, detached worktrees, and integration targets.
- **Multi-Agent Attribution**: Passively identifies `agy` (Antigravity), `claude` (Claude Code), `codex`, `cursor`, `grok`, `opencode`, `pi`, `aider`, `windsurf`, `copilot`, and custom agents from explicit manifests, worktree paths, commit trailers, and branch prefixes.
- **Pluggable Verification Watcher**: Reads pass/fail/running stage status live from `.merge-tree-verify.json`, `.verify/`, `target/verify/`, `$CARGO_TARGET_DIR`, or configured `target_roots`.
- **Open-Branch Focus & Live GitHub PR Discovery**: Defaults to `Open Only` (hiding already-merged branches behind quick view pills: `Open Only`, `PRs Only`, `All (+N merged)`). Optionally queries open GitHub PRs in a non-blocking background thread (`gh pr list`, ~60s TTL cache, disableable with `--no-github`), sorting open PR branches first with prominent PR badges, clickable links, PR titles, and `DRAFT`/`CONFLICT` flags.
- **Interactive SVG Merge DAG**: Responsive zoomable/pannable SVG canvas (`0.15x`–`4.0x` pointer-centered wheel zoom, drag-to-pan, two-finger touch pinch, `Fit`, `1:1` reset, `Auto-fit` toggle, and `Expand` fullscreen) with **5 standard graph layouts** (`layered-lr`, `layered-tb`, `force`, `radial`, `lanes`), **draggable node cards** (4px click/drag threshold, live connected edge redraw, dragged positions preserved across 2.5s auto-refreshes, and `Reset layout` button), and **explicit board Pin / Anchor & Home-In** (lock any node's coordinates onto the board via card pin button, Node Inspector `Pin to board`, or `p` hotkey, persisted per repo in `localStorage`, immune to layout switches/auto-refreshes/accidental drags, with clickable `Pinned` bookmark chips & `Center / Home` to smoothly jump back to any pinned node), preserving camera pan/zoom and active selection across live auto-refreshes, dependency-path highlighting on click (full upstream/downstream chain with unrelated node/edge dimming and clickable inspector path chips), explicit per-node merge-readiness pills (`Merged`, `Ready to merge`, `Still to merge`, `Needs rebase`, `Verifying`, `Blocked / Failed`, `Dirty / WIP`, `Baseline`), dark/light themes, search/status filters, hover tooltips, node inspector, wave progress bars, and an optional Private Track highlight box.
- **Atomic Progress & Wave CLI**: Built-in `init-progress`, `set-stream`, and `set-wave` subcommands update `.merge-tree-progress.json` atomically (`mkstemp` + `fsync` + `os.replace`) so concurrent agents never corrupt shared state.
- **Headless Snapshot Mode**: Emit human-readable tables or full JSON state via `merge-tree-live snapshot --json` for CI scripts and terminal checks.

---

## Architecture Preview

```text
+-----------------------------------------------------------------------------+
|                           Git Repository & Worktrees                        |
|  refs/heads/*  |  git worktree list  |  .verify / target/verify  |  configs |
+-------+-------------------+----------------------+--------------------+-----+
        |                   |                      |                    |
        v                   v                      v                    v
+---------------+   +---------------+      +---------------+    +-------------+
|   git_graph   |   |    agents     |      | verify_watch  |    |  progress   |
|  (read-only)  |-->| (attribution) |      | (stage files) |    | (atomic IO) |
+-------+-------+   +---------------+      +-------+-------+    +------+------+
        |                                          |                   |
        +------------------------------------------+-------------------+
                                                   |
                                                   v
                                        +--------------------+
                                        |   LiveStateCache   |
                                        | (ThreadingHTTP)    |
                                        +---------+----------+
                                                  | 127.0.0.1:8765
                              +-------------------+-------------------+
                              v                                       v
                    / , /index.html                     /api/state, /api/refresh
                   (Inline SVG/JS UI)                        /api/health
```

```mermaid
flowchart LR
    Git[Git CLI & Worktrees] --> Graph[git_graph]
    Agents[agents detector] --> Graph
    Verify[verify_watch] --> Graph
    Prog[.merge-tree-progress.json] --> Graph
    Cfg[.merge-tree-live.json] --> Graph
    Graph --> Cache[LiveStateCache]
    Cache --> Server[Loopback HTTP Server]
    Server --> Browser[Interactive SVG Dashboard]
    CLI[CLI: set-stream / set-wave] -->|atomic os.replace| Prog
```

---

## Quick Start

### Option 1: Run directly from a clone (zero install)

```bash
PYTHONPATH=src python3 -m merge_tree_live --repo /path/to/acme-app
```

### Option 2: Install with `uv`, `pipx`, or `pip`

```bash
# uv tool install (isolated CLI)
uv tool install /path/to/merge-tree-live

# pipx
pipx install /path/to/merge-tree-live

# editable pip install
pip install -e /path/to/merge-tree-live
```

### Option 3: Launch on the current repository

```bash
cd /path/to/acme-app
merge-tree-live
```

By default, `merge-tree-live` binds to `http://127.0.0.1:8765/`, warms the initial repository snapshot, and opens your default browser.

### Interactive DAG Controls

The DAG header provides a **Layout selector** (`Layered (L→R)`, `Layered (T→B)`, `Force-Directed`, `Radial`, `Swimlanes`), `Reset layout`, `Unpin all`, `−` / `%` / `+` zoom, `Fit`, `1:1` reset, `Auto-fit` (off after initial fit so live polls never jump your view), and `Expand` fullscreen. Drag any unpinned node card (after a 4px threshold) to reposition it with live connected edge redraw. Click the pin icon on a node card, click `Pin to board` in the Node Inspector, or press `p` while a node is selected to **lock** it onto the board (persisted per repo in `localStorage`, immune to layout switches, auto-refreshes, and accidental drags); click any chip in the **Pinned** bookmarks bar (or `Center / Home` in the inspector) to smoothly home the camera right back onto that node and highlight its dependency path. Use mouse wheel to zoom (`0.15x`–`4.0x`), drag empty canvas to pan, pinch on touchscreens, double-click empty canvas to fit, click any node or matrix row to highlight its full upstream/downstream dependency path (and click empty canvas, the selected node again, or `Esc` to clear), or focus the canvas for keyboard shortcuts (`+`/`=`, `-`, `0`, `f`, `p`, Arrow keys, `Esc`).

---

## CLI Reference

Invoking `merge-tree-live` without a subcommand defaults to `serve` (for example, `merge-tree-live --repo . --port 9000` runs `serve`).

| Subcommand | Purpose | Key Flags |
|---|---|---|
| `serve` *(default)* | Start the loopback HTTP dashboard server | `--repo`, `--host`, `--port`, `--interval`, `--progress`, `--config`, `--days`, `--max-branches`, `--no-open`, `--no-github` |
| `snapshot` | Print a one-shot text summary or JSON state | `--repo`, `--progress`, `--config`, `--days`, `--max-branches`, `--json`, `--no-github` |
| `init-progress` | Create an empty `.merge-tree-progress.json` atomically | `--repo`, `--progress`, `--title`, `--force` |
| `set-stream` | Atomically upsert a stream in the progress JSON | `--repo`, `--progress`, `--id` *(req)*, `--status`, `--agent`, `--note`, `--ref`, `--label`, `--pr`, `--target`, `--parent` *(repeatable)*, `--private` / `--public` |
| `set-wave` | Atomically upsert a wave or wave item | `--repo`, `--progress`, `--wave` *(req)*, `--wave-status`, `--item`, `--item-status`, `--detail` |
| *(global)* | Print help or version | `-h` / `--help`, `-V` / `--version` |

---

## Multi-Agent Integration

`merge-tree-live` supports **10 built-in agents** (`agy`, `claude`, `codex`, `cursor`, `grok`, `opencode`, `pi`, `aider`, `windsurf`, `copilot`) plus arbitrary custom agent names.

### Passive Attribution (No Setup Required)

Attribution follows strict precedence:
1. **Progress/Config manifest** (`agent` field or `set-stream --agent`)
2. **Worktree path** (e.g., `.gemini/`, `.claude/worktrees/`, `.codex/`, `.cursor/`, `.grok/`, `.opencode/`, `.pi/`, `.aider/`, `.windsurf/`, `.copilot/`, `/agents/<name>/`)
3. **Commit trailers** (`Agent:`, `X-Agent:`, `Tool:`, `Co-Authored-By:`, `Claude-Session:`, `Generated-By:`)
4. **Branch prefix** (`agy/`, `claude/`, `codex/`, `cursor/`, `grok/`, `opencode/`, `pi/`, `aider/`, `windsurf/`, `copilot/`)

### Check branch attribution

From the source tree, run `python3 -I -B -S scripts/check_agent.py`. This checks the branch detector without installing the package, reading Git history or starting the dashboard. The command exits zero when both examples match and prints one JSON line.

```json
{"ok":true,"branches":{"codex/task":"codex","feature/task":null}}
```

A nonzero exit indicates a mismatch or an unavailable detector. The `null` result means the branch prefix provides no agent attribution.

### Active Reporting from Any Agent

Agents running in parallel worktrees can update shared progress safely from shell hooks or tool steps:

```bash
merge-tree-live set-stream \
  --repo /path/to/acme-app \
  --id feature-auth \
  --ref feature/auth \
  --agent codex \
  --status in_progress \
  --note "Implementing JWT refresh rotation"
```

See [docs/agent-protocol.md](docs/agent-protocol.md) for a copy-pasteable agent contract.

---

## Documentation

Full guides, schemas, threat models, and multi-format diagrams live under [`docs/`](docs/README.md):

- [**Documentation Hub**](docs/README.md) — Complete index of guides and diagrams
- [**Purpose & Threat Model**](docs/purpose.md) — Motivation, loopback security posture, and privacy isolation
- [**Architecture**](docs/architecture.md) — Module breakdown, DAG layout algorithm, and polling flow
- [**Running & Configuration**](docs/running.md) — Installation, CLI flags, JSON schemas, and HTTP API reference
- [**How-To Guides**](docs/how-to.md) — Parallel agent swarm recipes, verification wiring, CI snapshots, troubleshooting
- [**Agent Protocol**](docs/agent-protocol.md) — Drop-in prompt/skill snippet for AI coding agents
- [**Diagrams**](docs/diagrams/README.md) — ASCII, Mermaid (`.mmd`), and native draw.io (`.drawio`) schematics

## License

Apache License 2.0 — see [LICENSE](LICENSE).
