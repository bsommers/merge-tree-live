# Visual Diagram Catalog

`merge-tree-live` ships architecture, dataflow, and verification lifecycle diagrams in three zero-lock-in formats:

| File | Format | Scope |
|---|---|---|
| [`ascii_architecture.txt`](ascii_architecture.txt) | Terminal ASCII | Full system architecture, dataflow, and verification state precedence |
| [`architecture.mmd`](architecture.mmd) | Mermaid (`flowchart LR`) | Component boundaries across inputs, discovery engine, HTTP cache, and UI |
| [`dataflow.mmd`](dataflow.mmd) | Mermaid (`sequenceDiagram`) | Startup, polling loop (`GET /api/state`), atomic CLI updates, and manual refresh (`POST /api/refresh`) |
| [`agent_lifecycle.mmd`](agent_lifecycle.mmd) | Mermaid (`stateDiagram-v2`) | Branch/stream status & verification state machine (`pending` -> `active` -> `in_progress`/`failed`/`dirty` -> `merged`) |
| [`architecture.drawio`](architecture.drawio) | Native draw.io XML | Swimlane component diagram with orthogonal connectors |
| [`dataflow.drawio`](dataflow.drawio) | Native draw.io XML | Runtime polling, cache TTL, and atomic progress update diagram |

## Viewing Instructions

- **ASCII**: `cat docs/diagrams/ascii_architecture.txt` in any terminal.
- **Mermaid (`.mmd`)**: Rendered automatically on GitHub, GitLab, VS Code Mermaid extensions, or [mermaid.live](https://mermaid.live).
- **draw.io (`.drawio`)**: Open in [app.diagrams.net](https://app.diagrams.net), draw.io Desktop, or the VS Code Draw.io Integration extension.
