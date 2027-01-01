# Purpose & Threat Model

## Problem Statement

Modern software development increasingly pairs human engineers with multiple concurrent AI coding agents (`agy`, `claude`, `codex`, `cursor`, `grok`, `opencode`, `pi`, `aider`, `windsurf`, `copilot`) operating across separate `git worktree` directories and feature branches.

Traditional Git tools fail under parallel multi-agent execution:

1. **Fragmented visibility**: `git branch` and `git status` only show one checkout at a time; checking 6–12 worktrees requires repetitive shell loops.
2. **Opaque ownership**: Commits and branches rarely surface at a glance *which* agent owns which worktree, whether the working tree is dirty, or how far a branch has diverged from `main` or an integration branch like `integ/v1.2`.
3. **Disconnected verification**: Test runners and linters write status files locally inside each worktree (or an external target directory), invisible from a branch graph.
4. **Unsafe concurrent state edits**: Naive scripts overwriting a shared JSON status file corrupt it when two agents finish simultaneously.
5. **Heavyweight dependencies**: Installing Node toolchains or cloud SaaS dashboards just to inspect local branches introduces supply-chain surface and latency.

`merge-tree-live` solves this with a **zero-dependency, local-first live DAG dashboard** that inspects Git state passively and coordinates optional agent progress atomically.

---

## Design Principles

- **Zero External Dependencies**: Relies solely on the Python 3.10+ standard library and the local `git` executable.
- **Read-Only Git Inspection**: `git_graph.py` never runs mutating Git commands (`checkout`, `merge`, `reset`, `fetch`, `push`). It only executes read-only queries (`rev-parse`, `symbolic-ref`, `tag --list`, `status --porcelain`, `worktree list`, `merge-base`, `rev-list`, `show`, `for-each-ref`, `config --get-regexp`).
- **Graceful Degradation**: Works out of the box with zero configuration files. Progress manifests (`.merge-tree-progress.json`) and topology overlays (`.merge-tree-live.json`) enhance the graph without being mandatory.
- **Atomic Persistence**: All manifest writes use `tempfile.mkstemp` inside the target directory, `os.fsync`, and `os.replace`, guaranteeing readers never observe partial or truncated JSON.

---

## Security & Privacy Threat Model

### 1. Network Exposure (Strict Loopback Default)

- **Default Binding**: `merge-tree-live serve` binds to `127.0.0.1:8765` by default (`--host 127.0.0.1`).
- **No Outbound Telemetry**: The server and browser UI make zero external network requests. All CSS, SVG rendering, and JavaScript live inline inside the single HTML document returned by `/` (`ui.py`). No CDN scripts, fonts, or analytics are loaded.
- **Cache Control**: Every HTTP response sets `Cache-Control: no-store` so stale repository metadata is not persisted in browser caches.
- **Guidance**: Only override `--host` (e.g., `0.0.0.0`) on trusted private networks or SSH tunnels, as the dashboard has no built-in authentication layer and exposes branch names, commit subjects, worktree filesystem paths, and progress notes.

### 2. Local Filesystem & Git Execution

- **Subprocess Safety**: All `git` invocations pass argument vectors (`list[str]`) directly to `subprocess.run(..., shell=False)` with a 10-second timeout (5 seconds for `git config`). Untrusted branch names or commit subjects are never interpolated into shell strings.
- **XSS Prevention**: All dynamic values rendered into the HTML/SVG DOM (`label`, `ref`, `subject`, `author`, `note`, `pr`, `worktree`, `agent`) pass through `esc()` HTML entity escaping in `ui.py`.
- **Single-Directory Atomic Writes**: `save_json_atomic` creates temporary files in the exact parent directory of the destination file so `os.replace` remains an atomic same-filesystem rename. On error, temp files are unlinked in a cleanup block.

### 3. Private Track Visual Separation

When teams coordinate public feature branches alongside embargoed security fixes or internal staging branches (for example `sec/token-fix` alongside `feature/auth`):

- Streams marked `"private": true` (via `.merge-tree-live.json` or `set-stream --private`) are grouped visually into a dashed amber bounding zone labeled by `private_label` (default `"Private Track"`), badge-tagged `PRIVATE`, and filterable via **Private only**.
- `.gitignore` excludes `.merge-tree-progress.json` and `.merge-tree-live.json` by default so local coordination manifests and private track annotations are not accidentally committed to a public repository.
- Note: Private track separation is a **local UI/filtering boundary**, not cryptographic encryption. Anyone with access to the local loopback HTTP endpoint can view `/api/state`.
