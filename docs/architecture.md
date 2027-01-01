# Architecture

`merge-tree-live` is structured as seven cohesive Python modules under `src/merge_tree_live/`, designed around a single read-only state discovery pipeline feeding a cached loopback HTTP server.

## Component Breakdown

| Module | Responsibility |
|---|---|
| [`cli.py`](../src/merge_tree_live/cli.py) | `argparse` CLI (`serve`, `snapshot`, `init-progress`, `set-stream`, `set-wave`) and argv normalization defaulting to `serve`. |
| [`git_graph.py`](../src/merge_tree_live/git_graph.py) | Read-only Git discovery (`for-each-ref`, `worktree list`, `merge-base`, `rev-list`), integration branch detection, overlay merging, and DAG edge construction. |
| [`agents.py`](../src/merge_tree_live/agents.py) | Registry of 10 known AI coding agents (`KNOWN_AGENTS`), deterministic custom agent normalization, and 4-tier passive attribution. |
| [`verify_watch.py`](../src/merge_tree_live/verify_watch.py) | Pluggable worktree verification inspector supporting `.merge-tree-verify.json`, `.verify/`, `target/verify/`, `$CARGO_TARGET_DIR`, and `git config *.targetRoot`. |
| [`progress.py`](../src/merge_tree_live/progress.py) | Schema normalization, `.merge-tree-live.json` & `.merge-tree-progress.json` (plus legacy `.harmonize-progress.json`) loading, and atomic `mkstemp` + `fsync` + `os.replace` writes. |
| [`server.py`](../src/merge_tree_live/server.py) | Thread-safe `LiveStateCache` (0.5s minimum TTL) and `MergeTreeHTTPServer` (`ThreadingHTTPServer`) serving HTML and JSON endpoints. |
| [`ui.py`](../src/merge_tree_live/ui.py) | Self-contained HTML/CSS/SVG/JS single-page dashboard rendered with zero external assets. |

---

## System Component Diagram

```mermaid
flowchart LR
    subgraph Inputs["Local Repository & Environment"]
        GIT["Git CLI (refs, worktrees, merge-base)"]
        WT["Worktree Directories (.verify, target/verify, .merge-tree-verify.json)"]
        CFG[".merge-tree-live.json"]
        PROG[".merge-tree-progress.json"]
    end

    subgraph Core["Discovery & Normalization Engine"]
        GG["git_graph.discover_repo_state()"]
        AG["agents.detect_agent()"]
        VW["verify_watch.inspect_worktree()"]
        PR["progress.load_progress() / load_json_file()"]
    end

    subgraph Serving["HTTP & CLI Layer"]
        CACHE["LiveStateCache (min_ttl=0.5s)"]
        HTTP["MergeTreeHTTPServer (127.0.0.1:8765)"]
        CLI["cli.py (serve / snapshot / set-stream / set-wave)"]
        UI["ui.py (Standalone SVG/JS Dashboard)"]
    end

    GIT --> GG
    CFG --> PR
    PROG --> PR
    PR --> GG
    WT --> VW
    GG --> AG
    AG --> GG
    VW --> GG
    GG --> CACHE
    CACHE --> HTTP
    HTTP --> UI
    CLI -->|serve / snapshot| GG
    CLI -->|atomic write| PROG
```

---

## Live Discovery Pipeline (`git_graph.discover_repo_state`)

Each call to `discover_repo_state()` constructs a complete `schema_version: 1` state snapshot in the following sequence:

1. **Resolve Root & Manifests**:
   - Calls `git rev-parse --show-toplevel` to anchor `root`.
   - Loads optional `.merge-tree-live.json` (`config`) and `.merge-tree-progress.json` (falling back to `.harmonize-progress.json` if present).
   - Discovers external build/verify roots from `git config --get-regexp \.targetRoot$` combined with `config.target_roots`.
   - Merges `config.streams` and `progress.streams` (progress entries override config entries per stream ID).
2. **Base Ref & Worktree Indexing**:
   - Resolves `base_ref` in order: `config.base_ref` -> `refs/remotes/origin/HEAD` -> `origin/main` -> `origin/master` -> `main` -> `master` -> `HEAD`.
   - Resolves `latest_tag` by sorting tags with `--sort=-v:refname` and preferring SemVer matches.
   - Parses `git worktree list --porcelain` and counts dirty files (`git status --porcelain`) per existing worktree.
3. **Ref Selection & Deduplication**:
   - Lists `refs/heads` and `refs/remotes/origin` sorted by `-committerdate`.
   - Drops `origin/<name>` if local `<name>` exists (unless `origin/<name>` is `base_ref`).
   - Pins `base_ref`, `head_ref`, worktree-checked-out branches, and overlay-referenced branches first, then fills remaining slots up to `--max-branches` (default `40`) within `--days` (default `14`).
   - Synthesizes a node for detached-HEAD worktrees (`detached-1`, `detached-2`, ...) and virtual overlay streams not yet backed by a Git branch.
4. **Per-Node Enrichment**:
   - Computes `ahead`, `behind`, `merge_base`, and `merged` (`git merge-base --is-ancestor`).
   - Runs `agents.detect_agent()` with precedence: `explicit` (progress/config) -> `worktree` path -> commit `trailers` -> `branch` prefix.
   - Runs `verify_watch.inspect_worktree()` on the node's worktree path.
   - Assigns node `kind` (`base`, `integration`, `branch`, `stream`) and `status` (`base`, `failed`, `in_progress`, `merged`, `dirty`, `active`, `pending`).
5. **Integration Detection & Edge Generation**:
   - Marks a branch as `kind: "integration"` if its name matches `^(origin/)?(integration|develop|dev|next|staging|release(/.*)?|harmonize.*)$` or if it absorbs `>= 2` distinct non-base nodes (when `<= 45` non-base nodes with SHAs are present).
   - Emits deduplicated directed edges:
     - `parent` edges from explicit `parents`
     - `base` edges from `base_node_id` when no explicit `parents` are specified
     - `target` edges to explicit `target`
     - `merge` edges when a branch is an ancestor of an `integration` node
6. **Aggregation**:
   - Computes `agents_summary`, `stats` (`total_nodes`, `active_nodes`, `merged_nodes`, `dirty_worktrees`, `verify_pass`, `verify_fail`, `verify_running`, `private_nodes`, `wave_progress_pct`), and returns the full JSON payload.

---

## Runtime Poll & Refresh Sequence

```mermaid
sequenceDiagram
    participant Browser as Browser UI (ui.py)
    participant Server as MergeTreeHTTPServer
    participant Cache as LiveStateCache
    participant Git as git_graph + verify_watch
    participant Agent as AI Agent / CLI

    Browser->>Server: GET /
    Server-->>Browser: Standalone HTML/CSS/SVG/JS

    loop Every intervalMs (default 2500ms)
        Browser->>Server: GET /api/state
        Server->>Cache: get(force=false)
        alt Cache age < 0.5s
            Cache-->>Server: Cached state dict
        else Cache expired or empty
            Cache->>Git: discover_repo_state()
            Git-->>Cache: Fresh state dict
            Cache-->>Server: Updated state dict
        end
        Server-->>Browser: JSON (Cache-Control: no-store)
        Browser->>Browser: Filter, layout SVG DAG, update DOM
    end

    Agent->>Agent: merge-tree-live set-stream ... (atomic os.replace)
    Browser->>Server: POST /api/refresh (User clicks Refresh)
    Server->>Cache: refresh() (force=true)
    Cache->>Git: discover_repo_state()
    Git-->>Cache: Fresh state dict
    Server-->>Browser: JSON
```

---

## Browser SVG DAG Layout Algorithm

`computeDagLayout(nodes, edges)` in `ui.py` renders an interactive left-to-right layered DAG with zero external graph libraries:

1. **Column (Lane) Assignment**:
   - Nodes with an integer `lane` override keep that exact column.
   - `kind === "base"` defaults to column `0`.
   - Remaining nodes compute longest-path depth `max(depth(parent) + 1)` across incoming edges (with cycle protection via a `visiting` set), defaulting to column `1`, and ensuring `kind === "integration"` nodes sit at column `>= 2`.
2. **Row Ordering & Private Zone Grouping**:
   - Within each column, non-private nodes are sorted above `private: true` nodes, `base` nodes first, then newest `committer_ts` first.
   - Fixed card geometry (`228 x 74` px, `88` px horizontal gap, `26` px vertical gap) guarantees readable badges and SHA labels.
   - If any visible node has `private: true`, a dashed amber `<rect class="private-zone">` wraps their bounding box with the configured `private_label`.
3. **Edge Routing**:
   - Edges connect the right midpoint `(x1 + w, y1 + h/2)` of the source card to the left midpoint `(x2, y2 + h/2)` of the target card via smooth cubic Bézier curves (`C x1+dx y1, x2-dx y2, x2 y2`), colored green when `merged: true` and dashed when `kind === "target"` and unmerged.
