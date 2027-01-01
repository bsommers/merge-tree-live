# How-To Guides & Recipes

Practical workflows for running `merge-tree-live` across single-developer branches, multi-agent swarms, verification pipelines, and CI checks.

---

## 1. Zero-Config Launch on Any Repository

Point `merge-tree-live` at any Git repository or worktree:

```bash
merge-tree-live --repo /path/to/acme-app
```

Useful startup options:
- Open on a specific port without launching a browser tab:
  ```bash
  merge-tree-live serve --repo /path/to/acme-app --port 9100 --no-open
  ```
- Show branches active over the last 60 days up to 100 branches:
  ```bash
  merge-tree-live serve --repo /path/to/acme-app --days 60 --max-branches 100
  ```

---

## 2. Multi-Agent Parallel Swarm Coordination

When dispatching several agents across parallel worktrees, initialize `.merge-tree-progress.json` once and let each agent record its stream and wave milestones atomically.

```bash
# 1. Initialize shared progress file (ignored by .gitignore)
merge-tree-live init-progress --repo /path/to/acme-app --title "v1.2 Feature Swarm"

# 2. Register wave items and agent streams
merge-tree-live set-wave \
  --repo /path/to/acme-app \
  --wave "Wave 1: Core Services" \
  --wave-status in_progress \
  --item "Auth Refactor" \
  --item-status in_progress \
  --detail "Worktree wt-auth"

merge-tree-live set-stream \
  --repo /path/to/acme-app \
  --id feature/auth \
  --ref feature/auth \
  --agent claude \
  --status in_progress \
  --target integ/v1.2 \
  --note "Implementing OAuth PKCE flow"

merge-tree-live set-stream \
  --repo /path/to/acme-app \
  --id feature/billing \
  --ref feature/billing \
  --agent codex \
  --status active \
  --target integ/v1.2 \
  --note "Adding webhook signature checks"

# 3. Mark an item and stream complete after merge
merge-tree-live set-wave \
  --repo /path/to/acme-app \
  --wave "Wave 1: Core Services" \
  --item "Auth Refactor" \
  --item-status done \
  --detail "Merged to integ/v1.2"

merge-tree-live set-stream \
  --repo /path/to/acme-app \
  --id feature/auth \
  --status merged \
  --pr "#104"
```

Because `set-stream` and `set-wave` write via `mkstemp` + `fsync` + `os.replace`, parallel agents updating different stream IDs will not leave truncated JSON on disk.

---

## 3. Integrating Specific AI Agents (`agy`, `claude`, `codex`, `cursor`, `grok`, `opencode`, `pi`)

Even without calling `set-stream`, `merge-tree-live` automatically attributes branches using **worktree paths**, **commit trailers**, and **branch prefixes**:

| Agent | Worktree Path Convention | Commit Trailer Example | Branch Prefix |
|---|---|---|---|
| `agy` (Antigravity) | `.../.gemini/...` or `.../.agy/...` | `Agent: agy` | `agy/*`, `antigravity/*` |
| `claude` | `.../.claude/worktrees/...` | `Co-Authored-By: Claude <noreply@anthropic.com>` or `Claude-Session: ...` | `claude/*`, `claude-code/*` |
| `codex` | `.../.codex/...` | `Co-Authored-By: OpenAI Codex <noreply@openai.com>` | `codex/*` |
| `cursor` | `.../.cursor/...` | `Co-Authored-By: Cursor <cursoragent@cursor.com>` | `cursor/*` |
| `grok` | `.../.grok/...` | `Co-Authored-By: Grok <noreply@x.ai>` | `grok/*` |
| `opencode` | `.../.opencode/...` | `Agent: opencode` | `opencode/*` |
| `pi` | `.../.pi/...` | `Agent: pi` | `pi/*`, `pi-agent/*` |
| `aider` | `.../.aider/...` | `Co-Authored-By: aider <aider@aider.chat>` | `aider/*` |
| `windsurf` | `.../.windsurf/...` | `Generated-By: Windsurf` | `windsurf/*` |
| `copilot` | `.../.copilot/...` | `Co-Authored-By: Copilot <copilot@github.com>` | `copilot/*` |
| *Custom agent* | `.../agents/<name>/...` or `.../agent-<name>/...` | `Agent: <name>` or `X-Agent: <name>` | *(use `--agent <name>`)* |

### Example Worktree Layout

```bash
git worktree add ../wt-claude/.claude/worktrees/auth -b claude/auth
git worktree add ../wt-codex/.codex/billing -b codex/billing
git worktree add ../wt-agy/.agy/ui -b agy/ui
```

---

## 4. Wiring CI and Verification Watchers

`merge-tree-live` polls verification results per worktree automatically using three zero-dependency conventions:

### Option A: Single JSON File (`.merge-tree-verify.json`)

Have your test wrapper write `<worktree>/.merge-tree-verify.json`:

```json
{
  "status": "PASS",
  "summary": "PASS 3/3 (12.4s)",
  "stages": [
    { "name": "lint", "status": "PASS", "secs": 1.1 },
    { "name": "unit", "status": "PASS", "secs": 4.5 },
    { "name": "integration", "status": "PASS", "secs": 6.8 }
  ]
}
```

### Option B: Stage Directory Tree (`.verify/` or `target/verify/`)

Compatible with scripted multi-stage verification gates:

```text
<worktree>/.verify/
├── STATUS            # Contains: PASS | FAIL | RUNNING
├── summary.tsv       # Optional: stage<TAB>status<TAB>secs
├── lint/
│   └── status        # Contains: PASS
└── integration/
    └── log           # Active log without `status` -> live RUNNING state!
```

When `integration/log` exists without `integration/status`, the dashboard immediately highlights the node as `RUNNING` and displays the active stage name in the Inspector.

### Option C: Shared External Target Root

If build artifacts and verify logs live outside the worktree (for example under `$CARGO_TARGET_DIR` or a shared cache drive):

```bash
git -C /path/to/acme-app config acme.targetRoot /var/cache/acme-targets
```

`verify_watch.py` discovers any `git config` key matching `*.targetRoot` and checks `<targetRoot>/<worktree_name>/verify` and `<targetRoot>/verify`.

---

## 5. Custom `.merge-tree-live.json` with Private Security Tracks

Create `<repo>/.merge-tree-live.json` to customize the base branch, add virtual planning nodes, define parent-child merge targets, and isolate sensitive security branches visually:

```json
{
  "title": "acme-app Release Train",
  "base_ref": "main",
  "private_label": "Security Track",
  "target_roots": ["/var/cache/acme-targets"],
  "streams": {
    "integ/v1.2": {
      "ref": "integ/v1.2",
      "label": "integ/v1.2",
      "kind": "integration",
      "lane": 2,
      "target": "main"
    },
    "feature/auth": {
      "ref": "feature/auth",
      "agent": "codex",
      "target": "integ/v1.2"
    },
    "sec/session-fix": {
      "ref": "sec/session-fix",
      "label": "Session Fix",
      "agent": "claude",
      "private": true,
      "parents": ["main"],
      "target": "main",
      "note": "Embargoed until advisory publication"
    },
    "release/v1.2.0": {
      "label": "v1.2.0 Tag & Release",
      "status": "pending",
      "parents": ["integ/v1.2", "sec/session-fix"],
      "lane": 3
    }
  }
}
```

In the UI, `sec/session-fix` renders inside a dashed amber **Security Track** bounding zone, and checking **Private only** isolates it immediately.

---

## 6. Headless JSON Snapshots in CI

Use `snapshot` in scripts, pre-merge gates, or terminal status checks without starting an HTTP server:

```bash
# Compact terminal table
merge-tree-live snapshot --repo /path/to/acme-app

# Full machine-readable JSON state
merge-tree-live snapshot --repo /path/to/acme-app --json | jq '.stats'
```

---

## 7. Troubleshooting Matrix

| Symptom | Likely Cause | Fix |
|---|---|---|
| Branch missing from DAG | Branch older than `--days 14` or exceeds `--max-branches 40` | Pass `--days 90 --max-branches 100` or reference it in `.merge-tree-progress.json` (pinned) |
| Agent badge not detected | Generic branch name without trailers or agent worktree path | Add `Agent: <name>` commit trailer or run `merge-tree-live set-stream --id <branch> --agent <name>` |
| Verify badge stays `IDLE` | Verification files written outside `.verify` / `target/verify` | Write `.merge-tree-verify.json` in worktree root, set `CARGO_TARGET_DIR`, or add `target_roots` to `.merge-tree-live.json` |
| UI shows `OFFLINE` pill | Server stopped or restarted on a different port | Check terminal running `merge-tree-live serve`; hit `/api/health` |
| Port `8765` already in use | Another instance or service bound `:8765` | Pass `--port 8766` (or `--port 0` for an ephemeral port) |
| `init-progress` exits with `1` | `.merge-tree-progress.json` already exists | Pass `--force` to reset, or use `set-stream` / `set-wave` to update in place |
