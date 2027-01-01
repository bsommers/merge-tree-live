# Agent Protocol (Drop-In Contract)

Copy and adapt this contract into your `AGENTS.md`, `CLAUDE.md`, or multi-agent orchestrator prompt so any AI coding agent (`agy`, `claude`, `codex`, `cursor`, `grok`, `opencode`, `pi`, `aider`, `windsurf`, `copilot`) reports live progress cleanly to `merge-tree-live`.

---

## Copy-Pasteable Agent Instructions

```markdown
## Live Merge-Tree Reporting

When working on a branch or worktree in this repository, keep `.merge-tree-progress.json` updated via `merge-tree-live` (never edit the JSON file directly without atomic replacement):

1. **On starting work on a branch**:
   ```sh
   merge-tree-live set-stream \
     --id "<branch-or-stream-id>" \
     --ref "<git-branch>" \
     --agent "<your-agent-id>" \
     --status in_progress \
     --note "<brief 1-line summary of current task>"
   ```

2. **On hitting a blocker or test failure**:
   ```sh
   merge-tree-live set-stream \
     --id "<branch-or-stream-id>" \
     --status blocked \
     --note "<concise reason or failing check>"
   ```

3. **On completing a wave task**:
   ```sh
   merge-tree-live set-wave \
     --wave "<Wave Title>" \
     --item "<Task Name>" \
     --item-status done \
     --detail "<verification result or PR>"
   ```

4. **On merging or finishing**:
   ```sh
   merge-tree-live set-stream \
     --id "<branch-or-stream-id>" \
     --status merged \
     --pr "<PR-number-or-url>" \
     --note "Merged and verified"
   ```

5. **Optional commit attribution**: Include an `Agent: <your-agent-id>` trailer in commit messages so passive discovery stays accurate even without a progress file.
```

---

## Field Rules & Concurrency Guarantees

- **Atomicity**: `merge-tree-live set-stream` and `set-wave` write via temporary file + `fsync` + `os.replace`.
- **Canonical Agent IDs**: `agy`, `claude`, `codex`, `cursor`, `grok`, `opencode`, `pi`, `aider`, `windsurf`, `copilot` (or any custom string).
- **Recommended Stream Statuses**: `pending`, `active`, `in_progress`, `dirty`, `blocked`, `failed`, `merged`.
- **Verification Output**: If your agent runs tests, writing `<worktree>/.merge-tree-verify.json` or `<worktree>/.verify/STATUS` + `<stage>/status` lets the dashboard display live `RUNNING` / `PASS` / `FAIL` badges automatically.
