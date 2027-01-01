# Documentation Hub

Welcome to the `merge-tree-live` documentation suite. Everything here is verified directly against the Python 3.10+ standard-library implementation in `src/merge_tree_live/`.

## Documentation Index

| Document | Audience | Contents |
|---|---|---|
| [Purpose & Threat Model](purpose.md) | Tech leads, security reviewers | Problem statement, design goals, loopback security model, atomic writes, and private track isolation |
| [Architecture](architecture.md) | Contributors, tool builders | Module responsibilities (`git_graph`, `agents`, `verify_watch`, `progress`, `server`, `ui`, `cli`), poll data flow, and DAG layout |
| [Running & Reference](running.md) | Operators, developers | Installation methods, all CLI subcommands & flags, `.merge-tree-live.json` & `.merge-tree-progress.json` schemas, HTTP API, exit codes |
| [How-To Guides](how-to.md) | Swarm coordinators, CI engineers | Step-by-step recipes for zero-config launch, multi-agent coordination, verification watchers, private tracks, and troubleshooting |
| [Agent Protocol](agent-protocol.md) | AI coding agents & prompt authors | Copy-pasteable contract for `agy`, `claude`, `codex`, `cursor`, `grok`, `opencode`, `pi`, and custom agents |
| [Visual Diagrams](diagrams/README.md) | Everyone | Terminal ASCII schematics, standalone Mermaid `.mmd` sources, and native `.drawio` vector files |

## Quick Links by Task

- **Start the dashboard right now**: [Running & Reference — Quick Launch](running.md#cli-reference)
- **Wire your test runner's output**: [How-To — Wiring CI and Verification Watchers](how-to.md#4-wiring-ci-and-verification-watchers)
- **Give an AI agent instructions**: [Agent Protocol](agent-protocol.md)
- **Inspect HTTP endpoints**: [Running & Reference — HTTP API Reference](running.md#http-api-reference)
