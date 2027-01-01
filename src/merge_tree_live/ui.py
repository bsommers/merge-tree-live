"""Self-contained live HTML/CSS/SVG/JS dashboard renderer."""

from __future__ import annotations


def render_dashboard_html(*, default_interval: float = 2.5) -> str:
    """Return the complete standalone single-page dashboard HTML."""
    interval_ms = max(500, int(round(default_interval * 1000)))
    return _HTML_TEMPLATE.replace("__DEFAULT_INTERVAL_MS__", str(interval_ms))


_HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>merge-tree-live</title>
  <style>
    :root {
      --bg: #0b101b;
      --bg-elev: #111827;
      --bg-card: #161f31;
      --bg-card-hover: #1d2840;
      --border: #26334d;
      --border-strong: #3b4f75;
      --text: #e5edf8;
      --text-muted: #93a4c3;
      --accent: #38bdf8;
      --green: #22c55e;
      --amber: #f59e0b;
      --red: #ef4444;
      --purple: #a855f7;
      --edge-default: #4b5e82;
      --edge-merged: #22c55e;
      --private-bg: rgba(245, 158, 11, 0.08);
      --private-border: rgba(245, 158, 11, 0.45);
      --shadow: 0 10px 30px rgba(0, 0, 0, 0.35);
      --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, "Liberation Mono", monospace;
      --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Inter, Helvetica, Arial, sans-serif;
    }

    html[data-theme="light"] {
      --bg: #f3f6fb;
      --bg-elev: #ffffff;
      --bg-card: #ffffff;
      --bg-card-hover: #f1f5fd;
      --border: #d5deec;
      --border-strong: #9fb2d1;
      --text: #111827;
      --text-muted: #556581;
      --accent: #0284c7;
      --green: #16a34a;
      --amber: #d97706;
      --red: #dc2626;
      --purple: #7c3aed;
      --edge-default: #94a3b8;
      --edge-merged: #16a34a;
      --private-bg: rgba(217, 119, 6, 0.08);
      --private-border: rgba(217, 119, 6, 0.45);
      --shadow: 0 6px 20px rgba(15, 23, 42, 0.08);
    }

    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: var(--sans);
      background: var(--bg);
      color: var(--text);
      line-height: 1.45;
    }

    .topbar {
      position: sticky;
      top: 0;
      z-index: 20;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      padding: 12px 20px;
      background: var(--bg-elev);
      border-bottom: 1px solid var(--border);
      box-shadow: var(--shadow);
    }

    .brand {
      display: flex;
      align-items: center;
      gap: 12px;
      flex-wrap: wrap;
    }
    .brand h1 {
      margin: 0;
      font-size: 18px;
      font-weight: 700;
      letter-spacing: -0.01em;
    }
    .pill {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 3px 9px;
      border-radius: 999px;
      font-size: 12px;
      font-family: var(--mono);
      border: 1px solid var(--border);
      background: var(--bg-card);
      color: var(--text-muted);
    }
    .pill.live { color: var(--green); border-color: rgba(34, 197, 94, 0.45); }
    .pill.paused { color: var(--amber); border-color: rgba(245, 158, 11, 0.45); }
    .pill.error { color: var(--red); border-color: rgba(239, 68, 68, 0.45); }
    .dot {
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: currentColor;
      display: inline-block;
    }

    .controls {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }
    button, select, input[type="search"] {
      background: var(--bg-card);
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 8px;
      padding: 6px 11px;
      font-size: 13px;
      font-family: inherit;
    }
    button {
      cursor: pointer;
      font-weight: 500;
      transition: background 0.15s, border-color 0.15s;
    }
    button:hover {
      background: var(--bg-card-hover);
      border-color: var(--border-strong);
    }
    button.primary {
      border-color: var(--accent);
      color: var(--accent);
    }

    .container {
      max-width: 1560px;
      margin: 0 auto;
      padding: 16px 20px 40px;
      display: flex;
      flex-direction: column;
      gap: 16px;
    }

    .kpi-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
      gap: 12px;
    }
    .kpi {
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 12px 14px;
    }
    .kpi-label {
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--text-muted);
    }
    .kpi-value {
      font-size: 22px;
      font-weight: 700;
      margin-top: 2px;
      font-family: var(--mono);
    }
    .kpi-sub {
      font-size: 12px;
      color: var(--text-muted);
      margin-top: 2px;
    }

    .filter-bar {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 10px;
      padding: 10px 14px;
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: 12px;
    }
    .filter-bar input[type="search"] {
      flex: 1 1 220px;
      min-width: 170px;
    }
    .view-pills {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      padding: 3px;
      border-radius: 10px;
      background: var(--bg);
      border: 1px solid var(--border);
    }
    .view-pill {
      border: 1px solid transparent;
      background: transparent;
      color: var(--text-muted);
      padding: 4px 10px;
      border-radius: 7px;
      font-size: 12.5px;
      font-weight: 600;
      white-space: nowrap;
    }
    .view-pill:hover {
      color: var(--text);
      background: var(--bg-card-hover);
      border-color: transparent;
    }
    .view-pill.active {
      background: rgba(56, 189, 248, 0.16);
      color: var(--accent);
      border-color: rgba(56, 189, 248, 0.45);
    }
    .view-pill[data-view="prs"].active {
      background: rgba(168, 85, 247, 0.18);
      color: var(--purple);
      border-color: rgba(168, 85, 247, 0.5);
    }
    .checkbox-label {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      font-size: 13px;
      color: var(--text-muted);
      cursor: pointer;
      user-select: none;
    }

    .dag-layout {
      display: grid;
      grid-template-columns: minmax(0, 1fr) 340px;
      gap: 16px;
      align-items: start;
    }
    @media (max-width: 1100px) {
      .dag-layout {
        grid-template-columns: 1fr;
      }
    }

    .panel {
      background: var(--bg-card);
      border: 1px solid var(--border);
      border-radius: 12px;
      overflow: hidden;
    }
    .panel-header {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      padding: 10px 14px;
      border-bottom: 1px solid var(--border);
      background: var(--bg-elev);
    }
    .panel-header h2 {
      margin: 0;
      font-size: 14px;
      font-weight: 600;
    }
    .dag-header-left {
      display: flex;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
    }
    .dag-toolbar {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      flex-wrap: wrap;
    }
    .dag-tool-btn {
      padding: 4px 8px;
      font-size: 12px;
      border-radius: 6px;
      line-height: 1.25;
      min-width: 28px;
    }
    .dag-tool-btn.active {
      border-color: var(--accent);
      color: var(--accent);
      background: rgba(56, 189, 248, 0.14);
    }
    .dag-tool-select {
      padding: 4px 8px;
      font-size: 12px;
      border-radius: 6px;
      line-height: 1.25;
      cursor: pointer;
    }
    .dag-zoom-readout {
      display: inline-block;
      min-width: 44px;
      text-align: center;
      font-family: var(--mono);
      font-size: 12px;
      color: var(--text-muted);
      padding: 0 2px;
      user-select: none;
    }
    .panel-body {
      padding: 14px;
    }

    .dag-canvas-wrap {
      width: 100%;
      height: clamp(420px, 58vh, 760px);
      min-height: 320px;
      position: relative;
      overflow: hidden;
      resize: vertical;
      cursor: grab;
      touch-action: none;
      user-select: none;
      outline: none;
      background-color: var(--bg);
      background-image: radial-gradient(circle, var(--border) 1px, transparent 1px);
      background-size: 22px 22px;
    }
    .dag-canvas-wrap.is-panning {
      cursor: grabbing;
    }
    .dag-canvas-wrap:focus-visible {
      box-shadow: inset 0 0 0 2px var(--accent);
    }
    .panel.dag-fullscreen {
      position: fixed;
      inset: 0;
      z-index: 100;
      width: 100vw;
      height: 100vh;
      border-radius: 0;
      border: none;
      display: flex;
      flex-direction: column;
    }
    .panel.dag-fullscreen .dag-canvas-wrap {
      flex: 1 1 auto;
      height: auto;
      min-height: 0;
      max-height: none;
      resize: none;
    }
    body.dag-fullscreen-open {
      overflow: hidden;
    }
    svg.dag-svg {
      display: block;
      width: 100%;
      height: 100%;
      shape-rendering: geometricPrecision;
    }
    .dag-empty {
      position: absolute;
      inset: 0;
      display: flex;
      align-items: center;
      justify-content: center;
      color: var(--text-muted);
      font-size: 14px;
      pointer-events: none;
    }
    .dag-hint {
      position: absolute;
      right: 10px;
      bottom: 8px;
      padding: 3px 8px;
      border-radius: 6px;
      font-size: 11px;
      font-family: var(--mono);
      color: var(--text-muted);
      background: rgba(17, 24, 39, 0.78);
      border: 1px solid var(--border);
      pointer-events: none;
    }
    html[data-theme="light"] .dag-hint {
      background: rgba(255, 255, 255, 0.88);
    }
    .dag-node {
      cursor: grab;
      transition: opacity 0.16s ease;
    }
    .dag-node.is-dragging {
      cursor: grabbing;
      transition: none;
    }
    .dag-node.is-dragging rect.node-box {
      fill: var(--bg-card-hover);
      stroke: var(--accent);
      stroke-width: 2.5;
      filter: drop-shadow(0 8px 18px rgba(0, 0, 0, 0.45));
    }
    .dag-node .pin-dot {
      opacity: 0;
      transition: opacity 0.15s ease;
    }
    .dag-node.is-pinned .pin-dot {
      opacity: 0.9;
    }
    .dag-node.is-locked-pin {
      cursor: pointer;
    }
    .dag-node.is-locked-pin rect.node-box {
      stroke: var(--amber);
      stroke-width: 2.2;
      filter: drop-shadow(0 0 6px rgba(245, 158, 11, 0.35));
    }
    .dag-node.is-homing rect.node-box {
      stroke: var(--accent);
      stroke-width: 3.2;
      filter: drop-shadow(0 0 16px rgba(56, 189, 248, 0.9));
    }
    .node-pin-btn {
      cursor: pointer;
      opacity: 0.55;
      transition: opacity 0.14s ease;
    }
    .dag-node:hover .node-pin-btn,
    .dag-node.is-locked-pin .node-pin-btn {
      opacity: 1;
    }
    .node-pin-btn rect {
      fill: var(--bg-card);
      stroke: var(--border-strong);
      stroke-width: 1;
      transition: fill 0.14s, stroke 0.14s;
    }
    .node-pin-btn:hover rect {
      stroke: var(--amber);
      fill: rgba(245, 158, 11, 0.18);
    }
    .dag-node.is-locked-pin .node-pin-btn rect {
      fill: rgba(245, 158, 11, 0.22);
      stroke: var(--amber);
    }
    .dag-pins-bar {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 6px;
      padding: 7px 14px;
      border-bottom: 1px solid var(--border);
      background: rgba(245, 158, 11, 0.06);
      font-size: 12px;
    }
    .dag-pins-label {
      font-size: 11px;
      font-weight: 700;
      font-family: var(--mono);
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: var(--amber);
      margin-right: 2px;
    }
    .pin-chip {
      display: inline-flex;
      align-items: center;
      border-radius: 999px;
      border: 1px solid rgba(245, 158, 11, 0.45);
      background: var(--bg-elev);
      overflow: hidden;
    }
    .pin-chip.active {
      border-color: var(--accent);
      box-shadow: 0 0 0 1px rgba(56, 189, 248, 0.35);
    }
    .pin-chip-home {
      display: inline-flex;
      align-items: center;
      gap: 5px;
      border: none;
      border-radius: 0;
      background: transparent;
      color: var(--text);
      padding: 3px 8px;
      font-size: 11.5px;
      font-family: var(--mono);
      font-weight: 600;
      cursor: pointer;
    }
    .pin-chip-home:hover {
      background: rgba(56, 189, 248, 0.14);
      color: var(--accent);
    }
    .pin-chip-remove {
      border: none;
      border-left: 1px solid var(--border);
      border-radius: 0;
      background: transparent;
      color: var(--text-muted);
      padding: 3px 7px;
      font-size: 12px;
      line-height: 1;
      cursor: pointer;
    }
    .pin-chip-remove:hover {
      background: rgba(239, 68, 68, 0.16);
      color: var(--red);
    }
    .inspector-actions {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
      margin-bottom: 12px;
    }
    .inspector-actions .dag-tool-btn.is-pinned-btn {
      border-color: var(--amber);
      color: var(--amber);
      background: rgba(245, 158, 11, 0.14);
    }
    #dag-viewport.is-transitioning {
      transition: transform 0.22s cubic-bezier(0.22, 1, 0.36, 1);
    }
    .swimlane-band {
      fill: rgba(148, 163, 184, 0.05);
      stroke: var(--border);
      stroke-width: 1;
      rx: 12;
      ry: 12;
    }
    .swimlane-band.lane-prs {
      fill: rgba(168, 85, 247, 0.06);
      stroke: rgba(168, 85, 247, 0.32);
    }
    .swimlane-band.lane-private {
      fill: var(--private-bg);
      stroke: var(--private-border);
      stroke-dasharray: 6 4;
    }
    .swimlane-label {
      font-size: 11px;
      font-weight: 700;
      font-family: var(--mono);
      fill: var(--text-muted);
      letter-spacing: 0.05em;
    }
    .swimlane-label.lane-prs { fill: var(--purple); }
    .swimlane-label.lane-private { fill: var(--amber); }
    .radial-ring {
      fill: none;
      stroke: var(--border);
      stroke-width: 1;
      stroke-dasharray: 4 6;
      opacity: 0.6;
    }
    .dag-node rect.node-box {
      fill: var(--bg-elev);
      stroke: var(--border-strong);
      stroke-width: 1.5;
      rx: 10;
      ry: 10;
      transition: stroke 0.15s, fill 0.15s, filter 0.15s;
    }
    .dag-node:hover rect.node-box {
      fill: var(--bg-card-hover);
      stroke: var(--accent);
    }
    .dag-node.is-private rect.node-box {
      stroke: var(--amber);
      stroke-dasharray: 5 3;
    }
    .dag-node.has-pr rect.node-box {
      stroke: var(--purple);
      stroke-width: 2;
    }
    .dag-node.has-pr.is-draft rect.node-box {
      stroke: var(--amber);
      stroke-dasharray: 5 3;
    }
    .dag-node.has-pr.is-conflict rect.node-box {
      stroke: var(--red);
      stroke-width: 2.2;
    }
    .dag-node.is-merged rect.node-box {
      stroke: var(--green);
    }
    .dag-node.is-failed rect.node-box {
      stroke: var(--red);
    }
    .dag-node.path-dimmed {
      opacity: 0.22;
    }
    .dag-node.path-active {
      opacity: 1;
    }
    .dag-node.path-active rect.node-box {
      stroke: var(--accent);
      stroke-width: 2.3;
      filter: drop-shadow(0 0 7px rgba(56, 189, 248, 0.5));
    }
    .dag-node.selected {
      opacity: 1;
    }
    .dag-node.selected rect.node-box {
      stroke: var(--accent);
      stroke-width: 2.8;
      filter: drop-shadow(0 0 11px rgba(56, 189, 248, 0.75));
    }
    .dag-edge {
      fill: none;
      stroke: var(--edge-default);
      stroke-width: 2;
      opacity: 0.85;
      transition: opacity 0.16s ease, stroke-width 0.16s ease;
    }
    .dag-edge.merged {
      stroke: var(--edge-merged);
      stroke-width: 2.5;
    }
    .dag-edge.pending-target {
      stroke-dasharray: 6 4;
    }
    .dag-edge.path-dimmed {
      opacity: 0.22;
    }
    .dag-edge.path-active {
      opacity: 1;
      stroke: var(--accent);
      stroke-width: 3;
      filter: drop-shadow(0 0 5px rgba(56, 189, 248, 0.55));
    }
    .dag-edge.merged.path-active {
      stroke: var(--green);
      filter: drop-shadow(0 0 5px rgba(34, 197, 94, 0.55));
    }
    .private-zone {
      fill: var(--private-bg);
      stroke: var(--private-border);
      stroke-width: 1.5;
      stroke-dasharray: 6 4;
      rx: 12;
      ry: 12;
      transition: opacity 0.16s ease;
    }
    .private-zone.path-dimmed {
      opacity: 0.22;
    }

    .tooltip {
      position: fixed;
      pointer-events: none;
      z-index: 150;
      background: var(--bg-elev);
      border: 1px solid var(--border-strong);
      border-radius: 8px;
      padding: 8px 10px;
      font-size: 12px;
      max-width: 340px;
      box-shadow: var(--shadow);
      display: none;
    }

    .inspector-empty {
      color: var(--text-muted);
      font-size: 13px;
      padding: 12px 0;
    }
    .kv-list {
      display: grid;
      grid-template-columns: 92px minmax(0, 1fr);
      gap: 6px 10px;
      font-size: 12.5px;
      margin: 0;
    }
    .kv-list dt {
      color: var(--text-muted);
      font-weight: 500;
    }
    .kv-list dd {
      margin: 0;
      word-break: break-word;
      font-family: var(--mono);
      font-size: 12px;
    }
    .kv-list dd.sans {
      font-family: var(--sans);
      font-size: 12.5px;
    }

    .badge {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      padding: 2px 7px;
      border-radius: 6px;
      font-size: 11px;
      font-weight: 600;
      font-family: var(--mono);
      text-transform: uppercase;
      border: 1px solid transparent;
    }
    .st-merged, .st-done, .st-pass { background: rgba(34, 197, 94, 0.16); color: var(--green); border-color: rgba(34, 197, 94, 0.35); }
    .st-active, .st-in_progress, .st-running { background: rgba(56, 189, 248, 0.16); color: var(--accent); border-color: rgba(56, 189, 248, 0.35); }
    .st-dirty, .st-pending, .st-blocked, .st-draft { background: rgba(245, 158, 11, 0.16); color: var(--amber); border-color: rgba(245, 158, 11, 0.35); }
    .st-failed, .st-fail, .st-conflict { background: rgba(239, 68, 68, 0.16); color: var(--red); border-color: rgba(239, 68, 68, 0.35); }
    .st-pr { background: rgba(168, 85, 247, 0.18); color: var(--purple); border-color: rgba(168, 85, 247, 0.45); }
    .st-base, .st-idle, .st-unknown { background: rgba(148, 163, 184, 0.14); color: var(--text-muted); border-color: var(--border); }
    .mr-merged { background: rgba(34, 197, 94, 0.14); color: var(--green); border-color: rgba(34, 197, 94, 0.35); }
    .mr-ready { background: rgba(34, 197, 94, 0.24); color: var(--green); border-color: rgba(34, 197, 94, 0.65); }
    .mr-still { background: rgba(56, 189, 248, 0.14); color: var(--accent); border-color: rgba(56, 189, 248, 0.35); }
    .mr-rebase { background: rgba(245, 158, 11, 0.18); color: var(--amber); border-color: rgba(245, 158, 11, 0.45); }
    .mr-verifying { background: rgba(56, 189, 248, 0.18); color: var(--accent); border-color: rgba(56, 189, 248, 0.45); }
    .mr-blocked { background: rgba(239, 68, 68, 0.18); color: var(--red); border-color: rgba(239, 68, 68, 0.45); }
    .mr-dirty { background: rgba(245, 158, 11, 0.16); color: var(--amber); border-color: rgba(245, 158, 11, 0.38); }
    .mr-baseline { background: rgba(148, 163, 184, 0.14); color: var(--text-muted); border-color: var(--border); }
    .inspector-node-head {
      display: flex;
      align-items: flex-start;
      justify-content: space-between;
      gap: 8px;
      margin-bottom: 10px;
    }
    .dep-section {
      margin-top: 12px;
      padding-top: 10px;
      border-top: 1px solid var(--border);
      display: flex;
      flex-direction: column;
      gap: 8px;
    }
    .dep-group-label {
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: var(--text-muted);
      margin-bottom: 4px;
    }
    .dep-chips {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
    }
    .dep-chip {
      display: inline-flex;
      align-items: center;
      gap: 5px;
      padding: 3px 8px;
      border-radius: 999px;
      font-size: 11.5px;
      font-family: var(--mono);
      background: var(--bg-elev);
      color: var(--text);
      border: 1px solid var(--border-strong);
      cursor: pointer;
    }
    .dep-chip:hover {
      border-color: var(--accent);
      color: var(--accent);
      background: var(--bg-card-hover);
    }
    .dep-chip-dot {
      width: 6px;
      height: 6px;
      border-radius: 50%;
      flex: 0 0 auto;
    }
    a.pr-link {
      color: var(--purple);
      text-decoration: none;
      font-weight: 700;
    }
    a.pr-link:hover {
      text-decoration: underline;
      filter: brightness(1.15);
    }

    .progress-bar-track {
      width: 100%;
      height: 10px;
      border-radius: 999px;
      background: var(--bg-elev);
      border: 1px solid var(--border);
      overflow: hidden;
    }
    .progress-bar-fill {
      height: 100%;
      background: linear-gradient(90deg, var(--accent), var(--green));
      transition: width 0.25s ease;
    }

    .waves-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
      gap: 12px;
      margin-top: 12px;
    }
    .wave-card {
      background: var(--bg-elev);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 12px;
    }
    .wave-card-head {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      margin-bottom: 8px;
    }
    .wave-items {
      list-style: none;
      margin: 0;
      padding: 0;
      display: flex;
      flex-direction: column;
      gap: 6px;
    }
    .wave-items li {
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: 8px;
      font-size: 12.5px;
      padding-top: 4px;
      border-top: 1px dashed var(--border);
    }

    .table-wrap { overflow-x: auto; }
    table {
      width: 100%;
      border-collapse: collapse;
      font-size: 13px;
    }
    th, td {
      text-align: left;
      padding: 9px 10px;
      border-bottom: 1px solid var(--border);
      white-space: nowrap;
    }
    th {
      font-size: 11px;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      color: var(--text-muted);
      background: var(--bg-elev);
    }
    tbody tr { cursor: pointer; }
    tbody tr:hover { background: var(--bg-card-hover); }
    tbody tr.has-pr { box-shadow: inset 3px 0 0 var(--purple); background: rgba(168, 85, 247, 0.05); }
    tbody tr.has-pr:hover { background: rgba(168, 85, 247, 0.11); }
    tbody tr.path-related { background: rgba(56, 189, 248, 0.07); }
    tbody tr.selected { background: rgba(56, 189, 248, 0.16); }
    td.mono { font-family: var(--mono); font-size: 12px; }
    td.wrap { white-space: normal; max-width: 300px; }

    .extras-grid {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
      gap: 16px;
    }
    .stage-list {
      margin-top: 10px;
      display: flex;
      flex-direction: column;
      gap: 4px;
    }
    .stage-row {
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-size: 12px;
      font-family: var(--mono);
      padding: 4px 8px;
      border-radius: 6px;
      background: var(--bg);
      border: 1px solid var(--border);
    }
    .muted { color: var(--text-muted); }
    .hidden { display: none !important; }
  </style>
</head>
<body>
  <header class="topbar">
    <div class="brand">
      <h1 id="title">merge-tree-live</h1>
      <span class="pill" id="repo-base">base: -</span>
      <span class="pill hidden" id="repo-tag">tag: -</span>
      <span class="pill live" id="live-pill"><span class="dot"></span><span id="live-text">LIVE</span></span>
      <span class="pill" id="updated-at">-</span>
    </div>
    <div class="controls">
      <select id="interval-select" title="Auto-refresh interval">
        <option value="1000">1s</option>
        <option value="2500">2.5s</option>
        <option value="5000">5s</option>
        <option value="10000">10s</option>
      </select>
      <button id="btn-pause">Pause</button>
      <button id="btn-refresh" class="primary">Refresh</button>
      <button id="btn-theme" title="Toggle dark/light theme">Theme</button>
    </div>
  </header>

  <main class="container">
    <section class="kpi-grid" id="kpi-grid"></section>

    <section class="filter-bar">
      <div class="view-pills" role="group" aria-label="Branch scope filter">
        <button type="button" class="view-pill active" id="pill-view-open" data-view="open" aria-pressed="true">Open Only</button>
        <button type="button" class="view-pill" id="pill-view-prs" data-view="prs" aria-pressed="false">PRs Only</button>
        <button type="button" class="view-pill" id="pill-view-all" data-view="all" aria-pressed="false">All (+0 merged)</button>
      </div>
      <input type="search" id="filter-search" placeholder="Search branches, PRs, commits, agents, notes..." />
      <select id="filter-status">
        <option value="">All statuses</option>
        <option value="active">Active</option>
        <option value="in_progress">In Progress</option>
        <option value="dirty">Dirty</option>
        <option value="merged">Merged</option>
        <option value="failed">Failed</option>
        <option value="blocked">Blocked</option>
        <option value="pending">Pending</option>
      </select>
      <select id="filter-agent">
        <option value="">All agents</option>
      </select>
      <label class="checkbox-label hidden" id="filter-private-wrap">
        <input type="checkbox" id="filter-private-only" /> Private only
      </label>
    </section>

    <section class="dag-layout">
      <div class="panel" id="dag-panel">
        <div class="panel-header">
          <div class="dag-header-left">
            <h2>Interactive Merge DAG</h2>
            <span class="muted" id="dag-meta" style="font-size:12px"></span>
          </div>
          <div class="dag-toolbar" role="toolbar" aria-label="DAG viewport controls">
            <select id="dag-layout-select" class="dag-tool-select" title="Graph layout mode" aria-label="Graph layout">
              <option value="layered-lr" selected>Layered (L&rarr;R)</option>
              <option value="layered-tb">Layered (T&rarr;B)</option>
              <option value="force">Force-Directed</option>
              <option value="radial">Radial</option>
              <option value="lanes">Swimlanes</option>
            </select>
            <button type="button" class="dag-tool-btn" id="btn-dag-reset-layout" title="Reset dragged unpinned node positions and re-apply layout">Reset layout</button>
            <button type="button" class="dag-tool-btn" id="btn-dag-unpin-all" title="Unpin all locked board pins" disabled>Unpin all</button>
            <button type="button" class="dag-tool-btn" id="btn-dag-zoom-out" title="Zoom out (-)" aria-label="Zoom out">&minus;</button>
            <span class="dag-zoom-readout" id="dag-zoom-readout" title="Current zoom level">100%</span>
            <button type="button" class="dag-tool-btn" id="btn-dag-zoom-in" title="Zoom in (+)" aria-label="Zoom in">+</button>
            <button type="button" class="dag-tool-btn" id="btn-dag-fit" title="Fit DAG to view (f)">Fit</button>
            <button type="button" class="dag-tool-btn" id="btn-dag-reset" title="Reset 1:1 zoom and recenter (0)">1:1</button>
            <button type="button" class="dag-tool-btn" id="btn-dag-autofit" aria-pressed="false" title="Auto-fit DAG on live refresh">Auto-fit</button>
            <button type="button" class="dag-tool-btn" id="btn-dag-fullscreen" aria-pressed="false" title="Toggle fullscreen DAG (Esc to exit)">Expand</button>
          </div>
        </div>
        <div class="dag-pins-bar hidden" id="dag-pins-bar" role="region" aria-label="Pinned node bookmarks"></div>
        <div class="dag-canvas-wrap" id="dag-wrap" tabindex="0" aria-label="Interactive Merge DAG canvas">
          <svg id="dag-svg" class="dag-svg" width="100%" height="100%" xmlns="http://www.w3.org/2000/svg">
            <defs>
              <marker id="arrow-default" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--edge-default)"></path>
              </marker>
              <marker id="arrow-merged" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--edge-merged)"></path>
              </marker>
              <marker id="arrow-active" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
                <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--accent)"></path>
              </marker>
            </defs>
            <g id="dag-viewport" transform="translate(0, 0) scale(1)"></g>
          </svg>
          <div class="dag-empty hidden" id="dag-empty">No streams match current filters.</div>
          <div class="dag-hint" aria-hidden="true">Click node path · Drag move · Pin lock (p) · Drag bg pan · Wheel zoom · Esc clear</div>
        </div>
      </div>

      <aside class="panel">
        <div class="panel-header">
          <h2>Node Inspector</h2>
          <span class="muted" id="inspector-kind" style="font-size:12px"></span>
        </div>
        <div class="panel-body" id="inspector-body">
          <div class="inspector-empty">Click any node in the DAG or row in the table to inspect commit, worktree, agent, and verification details.</div>
        </div>
      </aside>
    </section>

    <section class="panel hidden" id="waves-panel">
      <div class="panel-header">
        <h2>Waves Progress</h2>
        <span class="pill" id="waves-pct">0%</span>
      </div>
      <div class="panel-body">
        <div class="progress-bar-track">
          <div class="progress-bar-fill" id="waves-bar" style="width:0%"></div>
        </div>
        <div class="waves-grid" id="waves-grid"></div>
      </div>
    </section>

    <section class="panel">
      <div class="panel-header">
        <h2>Branch / Stream / Agent / Verify Matrix</h2>
        <span class="muted" id="matrix-count" style="font-size:12px"></span>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Stream / Branch</th>
              <th>Merge Readiness</th>
              <th>Status</th>
              <th>SHA</th>
              <th>Ahead / Behind</th>
              <th>Agent</th>
              <th>Verify</th>
              <th>PR</th>
              <th>Note / Subject</th>
            </tr>
          </thead>
          <tbody id="matrix-body"></tbody>
        </table>
      </div>
    </section>

    <section class="extras-grid hidden" id="extras-grid">
      <div class="panel hidden" id="hosts-panel">
        <div class="panel-header"><h2>Hosts</h2></div>
        <div class="panel-body" id="hosts-body"></div>
      </div>
      <div class="panel hidden" id="decisions-panel">
        <div class="panel-header"><h2>Decisions</h2></div>
        <div class="panel-body" id="decisions-body"></div>
      </div>
    </section>
  </main>

  <div class="tooltip" id="tooltip"></div>

  <script>
    (function () {
      const DEFAULT_INTERVAL = __DEFAULT_INTERVAL_MS__;
      const MIN_SCALE = 0.15;
      const MAX_SCALE = 4.0;
      const DRAG_THRESHOLD = 4;
      const PAN_STEP = 60;
      const NODE_W = 256;
      const NODE_H = 96;
      const VALID_LAYOUTS = ["layered-lr", "layered-tb", "force", "radial", "lanes"];

      let state = null;
      let selectedNodeId = null;
      let paused = false;
      let intervalMs = DEFAULT_INTERVAL;
      let timerId = null;
      let viewMode = "open"; // "open" (default, hides merged) | "prs" | "all"
      let hideMerged = true;
      let layoutMode = "layered-lr";

      // Dragged unpinned node positions preserved across live auto-refreshes.
      const pinnedPos = Object.create(null);
      // Explicitly locked board pins preserved across refreshes, layout switches, and reloads (localStorage keyed by repo).
      const lockedPins = Object.create(null);
      let loadedPinsRepoKey = null;
      let currentPositions = new Map();
      let currentBackdropsBounds = null;
      let activeNodeDrag = null;
      let pendingDagRender = false;
      let transitionTimer = null;
      let homingTimer = null;

      // Persistent DAG camera state preserved across live auto-refreshes.
      const dagView = { tx: 0, ty: 0, scale: 1 };
      let hasInitialFit = false;
      let autoFit = false;
      let isFullscreen = false;
      let dagBounds = { minX: 0, minY: 0, maxX: 680, maxY: 320 };
      let suppressClickUntil = 0;

      const $ = (id) => document.getElementById(id);

      function pinStorageKey() {
        const repoName = (state && state.repo && state.repo.name) ? String(state.repo.name) : "default";
        return "mtl-pins:" + repoName;
      }

      function loadLockedPinsIfNeeded() {
        if (!state || !state.repo) return;
        const key = pinStorageKey();
        if (loadedPinsRepoKey === key) return;
        loadedPinsRepoKey = key;
        for (const k of Object.keys(lockedPins)) delete lockedPins[k];
        try {
          const raw = localStorage.getItem(key);
          if (raw) {
            const parsed = JSON.parse(raw);
            if (parsed && typeof parsed === "object") {
              for (const [nid, pt] of Object.entries(parsed)) {
                if (pt && typeof pt.x === "number" && typeof pt.y === "number" && isFinite(pt.x) && isFinite(pt.y)) {
                  lockedPins[nid] = { x: pt.x, y: pt.y };
                }
              }
            }
          }
        } catch (_) {}
      }

      function saveLockedPins() {
        if (!state || !state.repo) return;
        try {
          const obj = {};
          for (const [nid, pt] of Object.entries(lockedPins)) {
            obj[nid] = { x: pt.x, y: pt.y };
          }
          localStorage.setItem(pinStorageKey(), JSON.stringify(obj));
        } catch (_) {}
      }

      function isNodeLockedPinned(nid) {
        return Boolean(nid && lockedPins[nid]);
      }

      function hasLockedPins() {
        return Object.keys(lockedPins).length > 0;
      }

      function hasPinnedPositions() {
        return Object.keys(pinnedPos).length > 0;
      }

      function updateResetLayoutButton() {
        const btn = $("btn-dag-reset-layout");
        if (btn) btn.classList.toggle("active", hasPinnedPositions());
        const unpinBtn = $("btn-dag-unpin-all");
        if (unpinBtn) {
          const count = Object.keys(lockedPins).length;
          unpinBtn.disabled = count === 0;
          unpinBtn.classList.toggle("active", count > 0);
          unpinBtn.textContent = count > 0 ? `Unpin all (${count})` : "Unpin all";
        }
      }

      function clearPinnedPositions() {
        for (const k of Object.keys(pinnedPos)) {
          delete pinnedPos[k];
        }
        updateResetLayoutButton();
      }

      function pinNode(nid) {
        if (!nid) return;
        const pos = currentPositions.get(nid) || pinnedPos[nid];
        const x = pos ? pos.x : 40;
        const y = pos ? pos.y : 40;
        lockedPins[nid] = { x: Math.round(x * 10) / 10, y: Math.round(y * 10) / 10 };
        delete pinnedPos[nid];
        saveLockedPins();
        renderAll();
      }

      function unpinNode(nid) {
        if (!nid || !lockedPins[nid]) return;
        delete lockedPins[nid];
        saveLockedPins();
        renderAll();
      }

      function togglePinNode(nid) {
        if (!nid) return;
        if (isNodeLockedPinned(nid)) {
          unpinNode(nid);
        } else {
          pinNode(nid);
        }
      }

      function clearLockedPins() {
        for (const k of Object.keys(lockedPins)) {
          delete lockedPins[k];
        }
        saveLockedPins();
        updateResetLayoutButton();
        if (state) {
          renderAll();
          smoothFitToView();
        }
      }

      function animateViewportTransition() {
        const vp = $("dag-viewport");
        if (!vp) return;
        vp.classList.add("is-transitioning");
        if (transitionTimer) clearTimeout(transitionTimer);
        transitionTimer = setTimeout(() => {
          vp.classList.remove("is-transitioning");
          transitionTimer = null;
        }, 240);
      }

      function smoothFitToView() {
        animateViewportTransition();
        hasInitialFit = true;
        fitToView();
      }

      function homeToNode(nid) {
        if (!nid || !state) return;
        const exists = (state.nodes || []).some((n) => n.id === nid);
        if (!exists) return;
        selectedNodeId = nid;
        if (!filteredNodes().some((n) => n.id === nid) && viewMode !== "all") {
          setViewMode("all");
        } else {
          renderAll();
        }
        const wrap = $("dag-wrap");
        const pos = currentPositions.get(nid) || lockedPins[nid];
        if (!wrap || !pos) return;
        const cw = wrap.clientWidth;
        const ch = wrap.clientHeight;
        if (cw < 10 || ch < 10) return;
        const nodeW = pos.w || NODE_W;
        const nodeH = pos.h || NODE_H;
        const cx = pos.x + nodeW / 2;
        const cy = pos.y + nodeH / 2;
        const targetScale = clamp(Math.max(dagView.scale, 1.0), 0.85, 1.35);
        animateViewportTransition();
        hasInitialFit = true;
        dagView.scale = targetScale;
        dagView.tx = cw / 2 - cx * targetScale;
        dagView.ty = ch / 2 - cy * targetScale;
        applyTransform();

        const vp = $("dag-viewport");
        if (vp) {
          const nodeEl = Array.from(vp.querySelectorAll(".dag-node")).find(
            (el) => el.getAttribute("data-node-id") === nid
          );
          if (nodeEl) {
            nodeEl.classList.add("is-homing");
            if (homingTimer) clearTimeout(homingTimer);
            homingTimer = setTimeout(() => {
              nodeEl.classList.remove("is-homing");
              homingTimer = null;
            }, 650);
          }
        }
      }

      function renderPinsBar() {
        const bar = $("dag-pins-bar");
        if (!bar) return;
        const pinIds = Object.keys(lockedPins);
        updateResetLayoutButton();
        if (pinIds.length === 0) {
          bar.classList.add("hidden");
          bar.innerHTML = "";
          return;
        }
        bar.classList.remove("hidden");
        const nodeById = new Map(((state && state.nodes) || []).map((n) => [n.id, n]));
        const pinIconSvg = '<svg width="11" height="11" viewBox="0 0 16 16" aria-hidden="true"><path d="M9.8 2.2l4 4-1.2 1.2-1.1-.4-2.5 2.5.7 2.2-1 1-2.5-2.5-3.2 3.2-1-1 3.2-3.2L2.7 6.7l1-1 2.2.7 2.5-2.5-.4-1.1z" fill="var(--amber)"></path></svg>';
        bar.innerHTML = '<span class="dag-pins-label">Pinned</span>' + pinIds.map((nid) => {
          const node = nodeById.get(nid);
          const lbl = node ? node.label : nid;
          const activeCls = nid === selectedNodeId ? " active" : "";
          return `<span class="pin-chip${activeCls}" data-pin-id="${esc(nid)}">
            <button type="button" class="pin-chip-home" data-home-id="${esc(nid)}" title="Home in on ${esc(lbl)}">${pinIconSvg}<span>Pin: ${esc(lbl)}</span></button>
            <button type="button" class="pin-chip-remove" data-unpin-id="${esc(nid)}" title="Unpin ${esc(lbl)}" aria-label="Unpin ${esc(lbl)}">&times;</button>
          </span>`;
        }).join("");

        bar.querySelectorAll(".pin-chip-home").forEach((btn) => {
          btn.addEventListener("click", () => homeToNode(btn.getAttribute("data-home-id")));
        });
        bar.querySelectorAll(".pin-chip-remove").forEach((btn) => {
          btn.addEventListener("click", () => unpinNode(btn.getAttribute("data-unpin-id")));
        });
      }

      function updateDagBoundsFromCurrent() {
        let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
        for (const p of currentPositions.values()) {
          minX = Math.min(minX, p.x);
          minY = Math.min(minY, p.y);
          maxX = Math.max(maxX, p.x + p.w);
          maxY = Math.max(maxY, p.y + p.h);
        }
        if (currentBackdropsBounds) {
          minX = Math.min(minX, currentBackdropsBounds.minX);
          minY = Math.min(minY, currentBackdropsBounds.minY);
          maxX = Math.max(maxX, currentBackdropsBounds.maxX);
          maxY = Math.max(maxY, currentBackdropsBounds.maxY);
        }
        if (isFinite(minX)) {
          dagBounds = { minX, minY, maxX, maxY };
        }
      }

      function clamp(val, lo, hi) {
        return Math.min(hi, Math.max(lo, val));
      }

      function applyTransform() {
        const vp = $("dag-viewport");
        if (vp) {
          vp.setAttribute(
            "transform",
            `translate(${dagView.tx.toFixed(2)}, ${dagView.ty.toFixed(2)}) scale(${dagView.scale.toFixed(4)})`
          );
        }
        const readout = $("dag-zoom-readout");
        if (readout) {
          readout.textContent = `${Math.round(dagView.scale * 100)}%`;
        }
      }

      function fitToView() {
        const wrap = $("dag-wrap");
        if (!wrap) return;
        const cw = wrap.clientWidth;
        const ch = wrap.clientHeight;
        if (cw < 10 || ch < 10) return;
        const bw = Math.max(1, dagBounds.maxX - dagBounds.minX);
        const bh = Math.max(1, dagBounds.maxY - dagBounds.minY);
        const pad = Math.min(36, Math.floor(Math.min(cw, ch) * 0.08));
        const availW = Math.max(40, cw - pad * 2);
        const availH = Math.max(40, ch - pad * 2);
        const nextScale = clamp(Math.min(availW / bw, availH / bh, 1.0), MIN_SCALE, MAX_SCALE);
        const cx = (dagBounds.minX + dagBounds.maxX) / 2;
        const cy = (dagBounds.minY + dagBounds.maxY) / 2;
        dagView.scale = nextScale;
        dagView.tx = cw / 2 - cx * nextScale;
        dagView.ty = ch / 2 - cy * nextScale;
        applyTransform();
      }

      function resetView() {
        const wrap = $("dag-wrap");
        if (!wrap) return;
        const cw = wrap.clientWidth;
        const ch = wrap.clientHeight;
        const cx = (dagBounds.minX + dagBounds.maxX) / 2;
        const cy = (dagBounds.minY + dagBounds.maxY) / 2;
        dagView.scale = 1;
        dagView.tx = cw / 2 - cx;
        dagView.ty = ch / 2 - cy;
        applyTransform();
      }

      function zoomAtPoint(factor, sx, sy) {
        const prevScale = dagView.scale;
        const nextScale = clamp(prevScale * factor, MIN_SCALE, MAX_SCALE);
        if (Math.abs(nextScale - prevScale) < 1e-6) return;
        const ratio = nextScale / prevScale;
        dagView.tx = sx - (sx - dagView.tx) * ratio;
        dagView.ty = sy - (sy - dagView.ty) * ratio;
        dagView.scale = nextScale;
        applyTransform();
      }

      function zoomAtCenter(factor) {
        const wrap = $("dag-wrap");
        if (!wrap) return;
        zoomAtPoint(factor, wrap.clientWidth / 2, wrap.clientHeight / 2);
      }

      function panBy(dx, dy) {
        dagView.tx += dx;
        dagView.ty += dy;
        applyTransform();
      }

      function setFullscreen(next) {
        isFullscreen = Boolean(next);
        const panel = $("dag-panel");
        const btn = $("btn-dag-fullscreen");
        if (panel) panel.classList.toggle("dag-fullscreen", isFullscreen);
        document.body.classList.toggle("dag-fullscreen-open", isFullscreen);
        if (btn) {
          btn.textContent = isFullscreen ? "Exit" : "Expand";
          btn.classList.toggle("active", isFullscreen);
          btn.setAttribute("aria-pressed", String(isFullscreen));
        }
        if (isFullscreen) {
          const wrap = $("dag-wrap");
          if (wrap) wrap.focus({ preventScroll: true });
        }
      }

      // DAG toolbar bindings
      const layoutSel = $("dag-layout-select");
      try {
        const savedLayout = localStorage.getItem("mtl-layout");
        if (VALID_LAYOUTS.includes(savedLayout)) {
          layoutMode = savedLayout;
        }
      } catch (_) {}
      if (layoutSel) {
        layoutSel.value = layoutMode;
        layoutSel.addEventListener("change", () => {
          const next = layoutSel.value;
          layoutMode = VALID_LAYOUTS.includes(next) ? next : "layered-lr";
          try { localStorage.setItem("mtl-layout", layoutMode); } catch (_) {}
          clearPinnedPositions();
          if (state) {
            renderDag(filteredNodes());
            smoothFitToView();
          }
        });
      }
      $("btn-dag-reset-layout").addEventListener("click", () => {
        clearPinnedPositions();
        if (state) {
          renderDag(filteredNodes());
          smoothFitToView();
        }
      });
      $("btn-dag-unpin-all").addEventListener("click", () => {
        clearLockedPins();
      });
      $("btn-dag-zoom-out").addEventListener("click", () => zoomAtCenter(1 / 1.2));
      $("btn-dag-zoom-in").addEventListener("click", () => zoomAtCenter(1.2));
      $("btn-dag-fit").addEventListener("click", () => {
        hasInitialFit = true;
        fitToView();
      });
      $("btn-dag-reset").addEventListener("click", () => {
        hasInitialFit = true;
        resetView();
      });
      $("btn-dag-autofit").addEventListener("click", () => {
        autoFit = !autoFit;
        const btn = $("btn-dag-autofit");
        btn.classList.toggle("active", autoFit);
        btn.setAttribute("aria-pressed", String(autoFit));
        if (autoFit) {
          hasInitialFit = true;
          fitToView();
        }
      });
      $("btn-dag-fullscreen").addEventListener("click", () => setFullscreen(!isFullscreen));

      // Pointer pan, two-pointer touch pinch zoom, wheel zoom, dblclick fit, keyboard navigation
      (function initDagInteraction() {
        const wrap = $("dag-wrap");
        const svg = $("dag-svg");
        const activePointers = new Map();
        let dragState = null;
        let pinchStart = null;

        function svgCoords(clientX, clientY) {
          const rect = svg.getBoundingClientRect();
          return { x: clientX - rect.left, y: clientY - rect.top };
        }

        function startPinch() {
          const pts = Array.from(activePointers.values());
          if (pts.length < 2) return;
          const p0 = svgCoords(pts[0].x, pts[0].y);
          const p1 = svgCoords(pts[1].x, pts[1].y);
          pinchStart = {
            dist: Math.max(1, Math.hypot(p1.x - p0.x, p1.y - p0.y)),
            midX: (p0.x + p1.x) / 2,
            midY: (p0.y + p1.y) / 2,
            tx: dagView.tx,
            ty: dagView.ty,
            scale: dagView.scale,
          };
          dragState = null;
          wrap.classList.remove("is-panning");
          suppressClickUntil = Date.now() + 300;
          $("tooltip").style.display = "none";
        }

        wrap.addEventListener("wheel", (ev) => {
          ev.preventDefault();
          const pt = svgCoords(ev.clientX, ev.clientY);
          let dy = ev.deltaY;
          if (ev.deltaMode === 1) dy *= 16;
          else if (ev.deltaMode === 2) dy *= 400;
          const factor = clamp(Math.exp(-dy * 0.0018), 0.65, 1.5);
          zoomAtPoint(factor, pt.x, pt.y);
        }, { passive: false });

        wrap.addEventListener("pointerdown", (ev) => {
          if (ev.pointerType === "mouse" && ev.button !== 0) return;
          wrap.focus({ preventScroll: true });
          activePointers.set(ev.pointerId, { x: ev.clientX, y: ev.clientY });

          if (activePointers.size === 1) {
            dragState = {
              pointerId: ev.pointerId,
              startX: ev.clientX,
              startY: ev.clientY,
              startTx: dagView.tx,
              startTy: dagView.ty,
              moved: false,
            };
          } else if (activePointers.size === 2) {
            startPinch();
          }
        });

        wrap.addEventListener("pointermove", (ev) => {
          if (!activePointers.has(ev.pointerId)) return;
          activePointers.set(ev.pointerId, { x: ev.clientX, y: ev.clientY });

          if (activePointers.size === 2 && pinchStart) {
            const pts = Array.from(activePointers.values());
            const p0 = svgCoords(pts[0].x, pts[0].y);
            const p1 = svgCoords(pts[1].x, pts[1].y);
            const curDist = Math.max(1, Math.hypot(p1.x - p0.x, p1.y - p0.y));
            const curMidX = (p0.x + p1.x) / 2;
            const curMidY = (p0.y + p1.y) / 2;
            const nextScale = clamp(pinchStart.scale * (curDist / pinchStart.dist), MIN_SCALE, MAX_SCALE);
            const wx = (pinchStart.midX - pinchStart.tx) / pinchStart.scale;
            const wy = (pinchStart.midY - pinchStart.ty) / pinchStart.scale;
            dagView.scale = nextScale;
            dagView.tx = curMidX - wx * nextScale;
            dagView.ty = curMidY - wy * nextScale;
            applyTransform();
            return;
          }

          if (dragState && dragState.pointerId === ev.pointerId) {
            const dx = ev.clientX - dragState.startX;
            const dy = ev.clientY - dragState.startY;
            if (!dragState.moved) {
              if (Math.hypot(dx, dy) < DRAG_THRESHOLD) return;
              dragState.moved = true;
              wrap.classList.add("is-panning");
              $("tooltip").style.display = "none";
              try { wrap.setPointerCapture(ev.pointerId); } catch (_) {}
            }
            suppressClickUntil = Date.now() + 250;
            dagView.tx = dragState.startTx + dx;
            dagView.ty = dragState.startTy + dy;
            applyTransform();
          }
        });

        function endPointer(ev) {
          if (!activePointers.has(ev.pointerId)) return;
          activePointers.delete(ev.pointerId);

          if (dragState && dragState.pointerId === ev.pointerId) {
            if (dragState.moved) {
              suppressClickUntil = Date.now() + 180;
              try { wrap.releasePointerCapture(ev.pointerId); } catch (_) {}
            }
            dragState = null;
            wrap.classList.remove("is-panning");
          }

          if (activePointers.size < 2) {
            const wasPinch = pinchStart !== null;
            pinchStart = null;
            if (wasPinch && activePointers.size === 1) {
              const [remId, remPt] = activePointers.entries().next().value;
              dragState = {
                pointerId: remId,
                startX: remPt.x,
                startY: remPt.y,
                startTx: dagView.tx,
                startTy: dagView.ty,
                moved: true,
              };
            }
          }
        }

        wrap.addEventListener("pointerup", endPointer);
        wrap.addEventListener("pointercancel", endPointer);

        wrap.addEventListener("dblclick", (ev) => {
          if (ev.target && ev.target.closest && ev.target.closest(".dag-node")) return;
          hasInitialFit = true;
          fitToView();
        });

        wrap.addEventListener("click", (ev) => {
          if (Date.now() < suppressClickUntil) return;
          if (ev.target && ev.target.closest && ev.target.closest(".dag-node")) return;
          if (selectedNodeId !== null) {
            selectedNodeId = null;
            renderAll();
          }
        });

        wrap.addEventListener("keydown", (ev) => {
          const step = ev.shiftKey ? PAN_STEP * 2.5 : PAN_STEP;
          if (ev.key === "+" || ev.key === "=") {
            ev.preventDefault();
            zoomAtCenter(1.2);
          } else if (ev.key === "-" || ev.key === "_") {
            ev.preventDefault();
            zoomAtCenter(1 / 1.2);
          } else if (ev.key === "0") {
            ev.preventDefault();
            hasInitialFit = true;
            resetView();
          } else if (ev.key === "f" || ev.key === "F") {
            ev.preventDefault();
            hasInitialFit = true;
            fitToView();
          } else if (ev.key === "ArrowLeft") {
            ev.preventDefault();
            panBy(step, 0);
          } else if (ev.key === "ArrowRight") {
            ev.preventDefault();
            panBy(-step, 0);
          } else if (ev.key === "ArrowUp") {
            ev.preventDefault();
            panBy(0, step);
          } else if (ev.key === "ArrowDown") {
            ev.preventDefault();
            panBy(0, -step);
          }
        });

        document.addEventListener("keydown", (ev) => {
          const tag = ev.target && ev.target.tagName ? ev.target.tagName.toUpperCase() : "";
          const typing = tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || (ev.target && ev.target.isContentEditable);
          if (!typing && (ev.key === "p" || ev.key === "P") && !ev.ctrlKey && !ev.metaKey && !ev.altKey && selectedNodeId !== null) {
            ev.preventDefault();
            togglePinNode(selectedNodeId);
            return;
          }
          if (ev.key === "Escape") {
            if (isFullscreen) {
              ev.preventDefault();
              setFullscreen(false);
            } else if (selectedNodeId !== null) {
              ev.preventDefault();
              selectedNodeId = null;
              renderAll();
            }
          }
        });

        if (typeof ResizeObserver !== "undefined") {
          let prevW = wrap.clientWidth;
          let prevH = wrap.clientHeight;
          const ro = new ResizeObserver((entries) => {
            const entry = entries[0];
            if (!entry) return;
            const w = entry.contentRect.width;
            const h = entry.contentRect.height;
            if (w < 10 || h < 10) return;
            if (!hasInitialFit && state && state.nodes && state.nodes.length > 0) {
              hasInitialFit = true;
              fitToView();
            } else if (autoFit && state && state.nodes && state.nodes.length > 0) {
              fitToView();
            } else if (prevW > 0 && prevH > 0) {
              dagView.tx += (w - prevW) / 2;
              dagView.ty += (h - prevH) / 2;
              applyTransform();
            }
            prevW = w;
            prevH = h;
          });
          ro.observe(wrap);
        }
      })();

      // Theme initialization
      const savedTheme = localStorage.getItem("mtl-theme");
      if (savedTheme === "light" || savedTheme === "dark") {
        document.documentElement.setAttribute("data-theme", savedTheme);
      } else if (window.matchMedia && window.matchMedia("(prefers-color-scheme: light)").matches) {
        document.documentElement.setAttribute("data-theme", "light");
      }

      $("btn-theme").addEventListener("click", () => {
        const cur = document.documentElement.getAttribute("data-theme") || "dark";
        const next = cur === "dark" ? "light" : "dark";
        document.documentElement.setAttribute("data-theme", next);
        localStorage.setItem("mtl-theme", next);
      });

      // Interval selector
      const sel = $("interval-select");
      const presetVals = Array.from(sel.options).map((o) => Number(o.value));
      if (!presetVals.includes(intervalMs)) {
        const opt = document.createElement("option");
        opt.value = String(intervalMs);
        opt.textContent = (intervalMs / 1000) + "s";
        sel.appendChild(opt);
      }
      sel.value = String(intervalMs);
      sel.addEventListener("change", () => {
        intervalMs = Number(sel.value) || 2500;
        scheduleNext();
      });

      $("btn-pause").addEventListener("click", () => {
        paused = !paused;
        $("btn-pause").textContent = paused ? "Resume" : "Pause";
        updateLivePill(paused ? "paused" : "live", paused ? "PAUSED" : "LIVE");
        scheduleNext();
      });

      $("btn-refresh").addEventListener("click", () => fetchState(true));

      function setViewMode(mode) {
        viewMode = (mode === "prs" || mode === "all") ? mode : "open";
        hideMerged = viewMode !== "all";
        for (const btn of document.querySelectorAll(".view-pill")) {
          const active = btn.getAttribute("data-view") === viewMode;
          btn.classList.toggle("active", active);
          btn.setAttribute("aria-pressed", String(active));
        }
        renderAll();
      }

      for (const btn of document.querySelectorAll(".view-pill")) {
        btn.addEventListener("click", () => setViewMode(btn.getAttribute("data-view")));
      }

      for (const id of ["filter-search", "filter-status", "filter-agent", "filter-private-only"]) {
        $(id).addEventListener("input", renderAll);
        $(id).addEventListener("change", renderAll);
      }

      function safeHttpUrl(url) {
        const s = String(url || "").trim();
        return /^https?:\/\//i.test(s) ? s : "";
      }

      function isOpenPr(n) {
        return Boolean(n && (n.pr_open || (n.has_pr && !n.merged)));
      }

      function prBadgeText(n) {
        if (!n) return "";
        if (n.pr_number != null) return "PR #" + n.pr_number;
        if (n.pr) {
          const raw = String(n.pr).trim();
          return /^PR\b/i.test(raw) ? raw : "PR " + raw;
        }
        return "";
      }

      function renderPrBadgesHtml(n, stopProp) {
        const text = prBadgeText(n);
        if (!text) return '<span class="muted">—</span>';
        const url = safeHttpUrl(n.pr_url);
        const stopAttr = stopProp ? ' onclick="event.stopPropagation()"' : "";
        const mainBadge = url
          ? `<a class="badge st-pr pr-link" href="${esc(url)}" target="_blank" rel="noopener noreferrer"${stopAttr}>${esc(text)} &#8599;</a>`
          : `<span class="badge st-pr">${esc(text)}</span>`;
        const draftBadge = n.pr_draft ? ' <span class="badge st-draft">DRAFT</span>' : "";
        const conflictBadge = n.pr_conflict ? ' <span class="badge st-conflict">CONFLICT</span>' : "";
        return mainBadge + draftBadge + conflictBadge;
      }

      const READINESS_META = {
        baseline: { label: "Baseline", cls: "mr-baseline", color: "var(--text-muted)" },
        merged: { label: "Merged", cls: "mr-merged", color: "var(--green)" },
        ready: { label: "Ready to merge", cls: "mr-ready", color: "var(--green)" },
        still: { label: "Still to merge", cls: "mr-still", color: "var(--accent)" },
        rebase: { label: "Needs rebase", cls: "mr-rebase", color: "var(--amber)" },
        verifying: { label: "Verifying", cls: "mr-verifying", color: "var(--accent)" },
        blocked: { label: "Blocked / Failed", cls: "mr-blocked", color: "var(--red)" },
        dirty: { label: "Dirty / WIP", cls: "mr-dirty", color: "var(--amber)" },
      };

      function computeMergeReadiness(n) {
        if (!n) return { key: "still", ...READINESS_META.still };
        if (n.merge_readiness && n.merge_readiness.key && READINESS_META[n.merge_readiness.key]) {
          const meta = READINESS_META[n.merge_readiness.key];
          return {
            key: n.merge_readiness.key,
            label: n.merge_readiness.label || meta.label,
            cls: meta.cls,
            color: meta.color,
          };
        }
        const kind = String(n.kind || "").toLowerCase();
        const status = String(n.status || "").toLowerCase();
        const verStatus = String((n.verify && n.verify.status) || "IDLE").toUpperCase();
        const dirtyCount = Number(n.dirty_count || 0);
        const behindBase = Number(n.behind_base != null ? n.behind_base : (n.behind || 0));
        const prMergeable = String(n.pr_mergeable || "").toUpperCase();
        const prConflict = Boolean(n.pr_conflict);
        const prDraft = Boolean(n.pr_draft);
        const prOpen = Boolean(n.pr_open);
        const hasPr = Boolean(n.has_pr);
        const merged = Boolean(n.merged);

        let key = "still";
        if (kind === "base" || kind === "tag" || status === "base") {
          key = "baseline";
        } else if (merged || status === "merged" || status === "done") {
          key = "merged";
        } else if (verStatus === "FAIL" || status === "failed" || status === "blocked") {
          key = "blocked";
        } else if (verStatus === "RUNNING" || status === "in_progress" || status === "running") {
          key = "verifying";
        } else if (dirtyCount > 0 || status === "dirty" || status === "wip" || Boolean(n.wip)) {
          key = "dirty";
        } else if (behindBase > 0 || prMergeable === "CONFLICTING" || prConflict) {
          key = "rebase";
        } else if (prDraft) {
          key = "dirty";
        } else if (
          behindBase === 0
          && dirtyCount === 0
          && (verStatus === "PASS" || ((prOpen || hasPr) && prMergeable === "MERGEABLE"))
        ) {
          key = "ready";
        }
        const meta = READINESS_META[key];
        return { key, label: meta.label, cls: meta.cls, color: meta.color };
      }

      function computeDependencyPath(nodeId, edges) {
        const ancestors = new Set();
        const descendants = new Set();
        const activeEdgeKeys = new Set();
        if (!nodeId || !Array.isArray(edges)) {
          return { ancestors, descendants, activeNodes: new Set(), activeEdgeKeys };
        }
        const incoming = new Map();
        const outgoing = new Map();
        for (const e of edges) {
          if (!e || !e.from || !e.to) continue;
          if (!outgoing.has(e.from)) outgoing.set(e.from, []);
          outgoing.get(e.from).push(e.to);
          if (!incoming.has(e.to)) incoming.set(e.to, []);
          incoming.get(e.to).push(e.from);
        }
        const upQueue = [nodeId];
        const seenUp = new Set([nodeId]);
        while (upQueue.length > 0) {
          const cur = upQueue.shift();
          for (const prev of (incoming.get(cur) || [])) {
            activeEdgeKeys.add(prev + "\0" + cur);
            if (!seenUp.has(prev)) {
              seenUp.add(prev);
              ancestors.add(prev);
              upQueue.push(prev);
            }
          }
        }
        const downQueue = [nodeId];
        const seenDown = new Set([nodeId]);
        while (downQueue.length > 0) {
          const cur = downQueue.shift();
          for (const next of (outgoing.get(cur) || [])) {
            activeEdgeKeys.add(cur + "\0" + next);
            if (!seenDown.has(next)) {
              seenDown.add(next);
              descendants.add(next);
              downQueue.push(next);
            }
          }
        }
        const activeNodes = new Set([nodeId, ...ancestors, ...descendants]);
        return { ancestors, descendants, activeNodes, activeEdgeKeys };
      }

      function esc(str) {
        return String(str == null ? "" : str)
          .replace(/&/g, "&amp;")
          .replace(/</g, "&lt;")
          .replace(/>/g, "&gt;")
          .replace(/"/g, "&quot;");
      }

      function statusClass(st) {
        const key = String(st || "unknown").toLowerCase().replace(/[^a-z0-9_]+/g, "_");
        return "badge st-" + key;
      }

      function updateLivePill(cls, text) {
        const pill = $("live-pill");
        pill.className = "pill " + cls;
        $("live-text").textContent = text;
      }

      function scheduleNext() {
        if (timerId) {
          clearTimeout(timerId);
          timerId = null;
        }
        if (!paused) {
          timerId = setTimeout(() => fetchState(false), intervalMs);
        }
      }

      async function fetchState(force) {
        try {
          const url = force ? "/api/refresh" : "/api/state";
          const opts = force ? { method: "POST" } : { method: "GET" };
          const resp = await fetch(url, opts);
          if (!resp.ok) throw new Error("HTTP " + resp.status);
          state = await resp.json();
          if (!paused) updateLivePill("live", "LIVE");
          renderAll();
        } catch (err) {
          updateLivePill("error", "OFFLINE");
        } finally {
          scheduleNext();
        }
      }

      function filteredNodes() {
        if (!state) return [];
        const q = $("filter-search").value.trim().toLowerCase();
        const st = $("filter-status").value.trim().toLowerCase();
        const ag = $("filter-agent").value.trim().toLowerCase();
        const privateOnly = $("filter-private-only").checked;

        return state.nodes.filter((n) => {
          if (viewMode === "prs") {
            if (!n.has_pr) return false;
          } else if (hideMerged) {
            const keepOpen = (
              n.kind === "base"
              || n.kind === "integration"
              || isOpenPr(n)
              || !n.merged
            );
            if (!keepOpen) return false;
          }
          if (privateOnly && !n.private) return false;
          if (st && String(n.status || "").toLowerCase() !== st) return false;
          if (ag && (!n.agent || String(n.agent.id || "").toLowerCase() !== ag)) return false;
          if (q) {
            const hay = [
              n.id, n.label, n.ref, n.sha, n.subject, n.author, n.note,
              n.pr, n.pr_title, n.pr_number != null ? "#" + n.pr_number : "",
              n.agent ? n.agent.label + " " + n.agent.id : "",
              n.verify ? n.verify.summary : "",
              computeMergeReadiness(n).label,
            ].join(" ").toLowerCase();
            if (!hay.includes(q)) return false;
          }
          return true;
        });
      }

      function renderHeaderAndKpis() {
        $("title").textContent = state.title || state.repo.name || "merge-tree-live";
        document.title = (state.title || state.repo.name) + " — merge-tree-live";
        $("repo-base").textContent = "base: " + state.repo.base_ref + (state.repo.base_sha ? " (" + state.repo.base_sha + ")" : "");
        if (state.repo.latest_tag) {
          $("repo-tag").textContent = "tag: " + state.repo.latest_tag;
          $("repo-tag").classList.remove("hidden");
        } else {
          $("repo-tag").classList.add("hidden");
        }
        const dt = state.generated_at ? new Date(state.generated_at) : new Date();
        $("updated-at").textContent = dt.toLocaleTimeString();

        // Populate agent dropdown preserving selection
        const agSel = $("filter-agent");
        const curAg = agSel.value;
        const agents = state.agents_summary || [];
        agSel.innerHTML = '<option value="">All agents</option>' +
          agents.map((a) => `<option value="${esc(a.id)}">${esc(a.label)} (${a.count})</option>`).join("");
        agSel.value = curAg;

        if ((state.stats.private_nodes || 0) > 0) {
          $("filter-private-wrap").classList.remove("hidden");
        } else {
          $("filter-private-wrap").classList.add("hidden");
          $("filter-private-only").checked = false;
        }

        const s = state.stats;
        const openPrCount = s.open_prs || 0;
        const mergedCount = s.merged_nodes || 0;
        $("pill-view-open").textContent = `Open Only (${s.active_nodes})`;
        $("pill-view-prs").textContent = openPrCount > 0 ? `PRs Only (${openPrCount})` : "PRs Only";
        $("pill-view-all").textContent = `All (+${mergedCount} merged)`;

        const prSubParts = [];
        if (s.draft_prs) prSubParts.push(`${s.draft_prs} draft`);
        if (s.conflict_prs) prSubParts.push(`${s.conflict_prs} conflict`);
        const prSub = prSubParts.length > 0 ? prSubParts.join(" · ") : (openPrCount > 0 ? "ready / open" : "none detected");

        const kpis = [
          { label: "Open Streams", value: s.active_nodes, sub: `${s.dirty_worktrees} dirty · ${state.repo.worktree_count} worktrees` },
          { label: "Open PRs", value: openPrCount, sub: prSub },
          { label: "Merged", value: mergedCount, sub: hideMerged ? "hidden by default" : "shown in view" },
          { label: "Verify Pass", value: s.verify_pass, sub: `${s.verify_running} running · ${s.verify_fail} fail` },
        ];
        if ((state.waves || []).length > 0) {
          kpis.push({ label: "Wave Progress", value: s.wave_progress_pct + "%", sub: `${state.waves.length} waves` });
        }
        if (s.private_nodes > 0) {
          kpis.push({ label: state.private_label || "Private", value: s.private_nodes, sub: "isolated track" });
        }
        $("kpi-grid").innerHTML = kpis.map((k) => `
          <div class="kpi">
            <div class="kpi-label">${esc(k.label)}</div>
            <div class="kpi-value">${esc(k.value)}</div>
            <div class="kpi-sub">${esc(k.sub)}</div>
          </div>
        `).join("");
      }

      function hashString32(str) {
        let h = 2166136261 >>> 0;
        const s = String(str || "");
        for (let i = 0; i < s.length; i++) {
          h ^= s.charCodeAt(i);
          h = Math.imul(h, 16777619) >>> 0;
        }
        return h >>> 0;
      }

      function compareNodesStable(a, b) {
        if (Boolean(a.private) !== Boolean(b.private)) return a.private ? 1 : -1;
        if (a.kind === "base") return -1;
        if (b.kind === "base") return 1;
        const aPr = isOpenPr(a) ? 1 : 0;
        const bPr = isOpenPr(b) ? 1 : 0;
        if (aPr !== bPr) return bPr - aPr;
        if (aPr && bPr && Boolean(a.pr_draft) !== Boolean(b.pr_draft)) {
          return a.pr_draft ? 1 : -1;
        }
        if (Boolean(a.merged) !== Boolean(b.merged)) return a.merged ? 1 : -1;
        const tsDiff = (b.committer_ts || 0) - (a.committer_ts || 0);
        if (tsDiff !== 0) return tsDiff;
        return String(a.id || "").localeCompare(String(b.id || ""));
      }

      function computeTopologicalDepths(nodes, edges) {
        const nodeMap = new Map(nodes.map((n) => [n.id, n]));
        const incoming = new Map(nodes.map((n) => [n.id, []]));
        const outgoing = new Map(nodes.map((n) => [n.id, []]));
        for (const e of edges) {
          if (nodeMap.has(e.from) && nodeMap.has(e.to)) {
            outgoing.get(e.from).push(e.to);
            incoming.get(e.to).push(e.from);
          }
        }
        const col = new Map();
        for (const n of nodes) {
          if (typeof n.lane === "number") {
            col.set(n.id, n.lane);
          } else if (n.kind === "base") {
            col.set(n.id, 0);
          }
        }
        const visiting = new Set();
        function depth(id) {
          if (col.has(id)) return col.get(id);
          if (visiting.has(id)) return 1;
          visiting.add(id);
          const parents = incoming.get(id) || [];
          let d = 1;
          if (parents.length > 0) {
            d = Math.max(...parents.map((p) => depth(p) + 1));
          }
          const n = nodeMap.get(id);
          if (n && n.kind === "integration" && d < 2) d = 2;
          visiting.delete(id);
          col.set(id, d);
          return d;
        }
        for (const n of nodes) depth(n.id);
        return { col, incoming, outgoing };
      }

      function resolveRectOverlaps(coords, padX, padY, maxPasses) {
        const ids = Array.from(coords.keys()).sort();
        const minW = NODE_W + padX;
        const minH = NODE_H + padY;
        for (let pass = 0; pass < maxPasses; pass++) {
          let moved = false;
          for (let i = 0; i < ids.length; i++) {
            const a = coords.get(ids[i]);
            for (let j = i + 1; j < ids.length; j++) {
              const b = coords.get(ids[j]);
              const dx = b.x - a.x;
              const dy = b.y - a.y;
              const ox = minW - Math.abs(dx);
              const oy = minH - Math.abs(dy);
              if (ox > 0 && oy > 0) {
                moved = true;
                if (ox < oy) {
                  const sign = dx === 0 ? ((i + j) % 2 === 0 ? 1 : -1) : Math.sign(dx);
                  const push = ox * 0.52;
                  a.x -= sign * push;
                  b.x += sign * push;
                } else {
                  const sign = dy === 0 ? ((i + j) % 2 === 0 ? 1 : -1) : Math.sign(dy);
                  const push = oy * 0.52;
                  a.y -= sign * push;
                  b.y += sign * push;
                }
              }
            }
          }
          if (!moved) break;
        }
      }

      function layoutLayeredLR(nodes, edges, depthInfo) {
        const byCol = new Map();
        for (const n of nodes) {
          const c = depthInfo.col.get(n.id) || 0;
          if (!byCol.has(c)) byCol.set(c, []);
          byCol.get(c).push(n);
        }
        const sortedCols = Array.from(byCol.keys()).sort((a, b) => a - b);
        const colIndex = new Map(sortedCols.map((c, idx) => [c, idx]));

        const GAP_X = 92;
        const GAP_Y = 26;
        const PAD_X = 32;
        const PAD_Y = 38;

        const positions = new Map();
        let maxY = 0;
        let maxX = 0;

        for (const c of sortedCols) {
          const list = byCol.get(c);
          list.sort(compareNodesStable);
          const ci = colIndex.get(c);
          const x = PAD_X + ci * (NODE_W + GAP_X);
          list.forEach((n, rowIdx) => {
            const y = PAD_Y + rowIdx * (NODE_H + GAP_Y);
            positions.set(n.id, { x, y, w: NODE_W, h: NODE_H });
            if (x + NODE_W > maxX) maxX = x + NODE_W;
            if (y + NODE_H > maxY) maxY = y + NODE_H;
          });
        }
        return {
          positions,
          backdrops: [],
          width: Math.max(680, maxX + PAD_X + 20),
          height: Math.max(320, maxY + PAD_Y + 20),
        };
      }

      function layoutLayeredTB(nodes, edges, depthInfo) {
        const byRow = new Map();
        for (const n of nodes) {
          const r = depthInfo.col.get(n.id) || 0;
          if (!byRow.has(r)) byRow.set(r, []);
          byRow.get(r).push(n);
        }
        const sortedRows = Array.from(byRow.keys()).sort((a, b) => a - b);
        const GAP_X = 28;
        const GAP_Y = 82;
        const PAD_X = 36;
        const PAD_Y = 36;

        let widestRow = 0;
        for (const r of sortedRows) {
          const list = byRow.get(r);
          list.sort(compareNodesStable);
          const rowW = list.length * NODE_W + Math.max(0, list.length - 1) * GAP_X;
          if (rowW > widestRow) widestRow = rowW;
        }

        const positions = new Map();
        let maxX = 0;
        let maxY = 0;
        sortedRows.forEach((r, ri) => {
          const list = byRow.get(r);
          const rowW = list.length * NODE_W + Math.max(0, list.length - 1) * GAP_X;
          const startX = PAD_X + Math.round((widestRow - rowW) / 2);
          const y = PAD_Y + ri * (NODE_H + GAP_Y);
          list.forEach((n, idx) => {
            const x = startX + idx * (NODE_W + GAP_X);
            positions.set(n.id, { x, y, w: NODE_W, h: NODE_H });
            if (x + NODE_W > maxX) maxX = x + NODE_W;
            if (y + NODE_H > maxY) maxY = y + NODE_H;
          });
        });

        return {
          positions,
          backdrops: [],
          width: Math.max(680, maxX + PAD_X + 20),
          height: Math.max(320, maxY + PAD_Y + 20),
        };
      }

      function layoutForce(nodes, edges, depthInfo) {
        const sorted = [...nodes].sort((a, b) => String(a.id || "").localeCompare(String(b.id || "")));
        const coords = new Map();
        const vels = new Map();
        const goldenAngle = 2.399963229728653;

        // Deterministic seeded initial placement (zero Math.random()).
        sorted.forEach((n, idx) => {
          const h = hashString32(n.id);
          const depth = depthInfo.col.get(n.id) || 0;
          const angle = idx * goldenAngle + ((h % 360) * Math.PI) / 1800;
          const rad = n.kind === "base" ? 0 : (170 + Math.sqrt(idx + 1) * 140);
          const x = depth * 180 + Math.cos(angle) * rad;
          const y = Math.sin(angle) * rad;
          coords.set(n.id, { x, y });
          vels.set(n.id, { vx: 0, vy: 0 });
        });

        const ids = sorted.map((n) => n.id);
        const validEdges = edges.filter((e) => coords.has(e.from) && coords.has(e.to) && e.from !== e.to);
        const ITERATIONS = 160;
        const IDEAL_LEN = 330;
        const REPULSE_K = 140000;
        const SPRING_K = 0.045;
        const GRAVITY_K = 0.012;
        const DAMPING = 0.82;
        const MAX_STEP = 42;

        for (let iter = 0; iter < ITERATIONS; iter++) {
          const forces = new Map();
          for (const id of ids) forces.set(id, { fx: 0, fy: 0 });

          // Pairwise anisotropic repulsion accounting for card aspect ratio.
          for (let i = 0; i < ids.length; i++) {
            const idA = ids[i];
            const a = coords.get(idA);
            const fA = forces.get(idA);
            for (let j = i + 1; j < ids.length; j++) {
              const idB = ids[j];
              const b = coords.get(idB);
              const fB = forces.get(idB);
              let dx = b.x - a.x;
              let dy = b.y - a.y;
              if (Math.abs(dx) < 0.01 && Math.abs(dy) < 0.01) {
                const seedDir = ((hashString32(idA + ":" + idB) % 360) * Math.PI) / 180;
                dx = Math.cos(seedDir) * 2;
                dy = Math.sin(seedDir) * 2;
              }
              const nx = dx / (NODE_W + 44);
              const ny = dy / (NODE_H + 34);
              const normDistSq = Math.max(0.08, nx * nx + ny * ny);
              const dist = Math.max(12, Math.hypot(dx, dy));
              const mag = Math.min(260, REPULSE_K / (dist * dist + 1400) + (normDistSq < 1.3 ? 34 / normDistSq : 0));
              const ux = dx / dist;
              const uy = dy / dist;
              fA.fx -= ux * mag;
              fA.fy -= uy * mag;
              fB.fx += ux * mag;
              fB.fy += uy * mag;
            }
          }

          // Edge spring attraction.
          for (const e of validEdges) {
            const a = coords.get(e.from);
            const b = coords.get(e.to);
            const dx = b.x - a.x;
            const dy = b.y - a.y;
            const dist = Math.max(1, Math.hypot(dx, dy));
            const pull = (dist - IDEAL_LEN) * SPRING_K;
            const ux = dx / dist;
            const uy = dy / dist;
            forces.get(e.from).fx += ux * pull;
            forces.get(e.from).fy += uy * pull;
            forces.get(e.to).fx -= ux * pull;
            forces.get(e.to).fy -= uy * pull;
          }

          // Gentle centering gravity + cooling.
          const cool = 1 - (iter / ITERATIONS) * 0.6;
          for (const id of ids) {
            const p = coords.get(id);
            const f = forces.get(id);
            const v = vels.get(id);
            f.fx -= p.x * GRAVITY_K;
            f.fy -= p.y * GRAVITY_K;
            v.vx = (v.vx + f.fx * cool) * DAMPING;
            v.vy = (v.vy + f.fy * cool) * DAMPING;
            const speed = Math.hypot(v.vx, v.vy);
            if (speed > MAX_STEP) {
              v.vx = (v.vx / speed) * MAX_STEP;
              v.vy = (v.vy / speed) * MAX_STEP;
            }
            p.x += v.vx;
            p.y += v.vy;
          }

          if (iter % 4 === 3) {
            resolveRectOverlaps(coords, 28, 22, 2);
          }
        }

        // Final deterministic overlap elimination so no cards overlap.
        resolveRectOverlaps(coords, 34, 26, 48);

        let minX = Infinity, minY = Infinity;
        for (const p of coords.values()) {
          if (p.x < minX) minX = p.x;
          if (p.y < minY) minY = p.y;
        }
        const PAD_X = 40;
        const PAD_Y = 40;
        const positions = new Map();
        let maxX = 0, maxY = 0;
        for (const n of nodes) {
          const p = coords.get(n.id);
          const x = Math.round((p.x - minX + PAD_X) * 10) / 10;
          const y = Math.round((p.y - minY + PAD_Y) * 10) / 10;
          positions.set(n.id, { x, y, w: NODE_W, h: NODE_H });
          if (x + NODE_W > maxX) maxX = x + NODE_W;
          if (y + NODE_H > maxY) maxY = y + NODE_H;
        }
        return {
          positions,
          backdrops: [],
          width: Math.max(680, maxX + PAD_X + 20),
          height: Math.max(320, maxY + PAD_Y + 20),
        };
      }

      function layoutRadial(nodes, edges, depthInfo) {
        const byDepth = new Map();
        for (const n of nodes) {
          const d = depthInfo.col.get(n.id) || 0;
          if (!byDepth.has(d)) byDepth.set(d, []);
          byDepth.get(d).push(n);
        }
        const sortedDepths = Array.from(byDepth.keys()).sort((a, b) => a - b);
        const coords = new Map();
        const angleMap = new Map();
        const ringRadii = [];

        let prevR = 0;
        sortedDepths.forEach((d, ringIdx) => {
          const list = byDepth.get(d);
          // Order nodes near their parent's angular sector, breaking ties deterministically.
          list.sort((a, b) => {
            const avgParentAngle = (node) => {
              const parents = (depthInfo.incoming.get(node.id) || []).filter((pid) => angleMap.has(pid));
              if (parents.length === 0) return null;
              let sx = 0, sy = 0;
              for (const pid of parents) {
                const ang = angleMap.get(pid);
                sx += Math.cos(ang);
                sy += Math.sin(ang);
              }
              return Math.atan2(sy, sx);
            };
            const aa = avgParentAngle(a);
            const ab = avgParentAngle(b);
            if (aa !== null && ab !== null && Math.abs(aa - ab) > 1e-4) {
              return aa - ab;
            }
            return compareNodesStable(a, b);
          });

          if (ringIdx === 0 && list.length === 1) {
            coords.set(list[0].id, { x: -NODE_W / 2, y: -NODE_H / 2 });
            angleMap.set(list[0].id, -Math.PI / 2);
            prevR = 0;
            return;
          }

          const minSpacing = Math.max(NODE_W * 0.92 + 40, 270);
          const minRForCount = list.length <= 1 ? 0 : (list.length * minSpacing) / (2 * Math.PI);
          const r = ringIdx === 0
            ? Math.max(185, minRForCount)
            : Math.max(prevR + 230, minRForCount);
          ringRadii.push(r);
          prevR = r;

          const startAngle = -Math.PI / 2;
          const step = (2 * Math.PI) / list.length;
          list.forEach((n, i) => {
            const ang = startAngle + i * step;
            angleMap.set(n.id, ang);
            coords.set(n.id, {
              x: Math.cos(ang) * r - NODE_W / 2,
              y: Math.sin(ang) * r - NODE_H / 2,
            });
          });
        });

        resolveRectOverlaps(coords, 24, 20, 24);

        let minX = Infinity, minY = Infinity;
        for (const p of coords.values()) {
          if (p.x < minX) minX = p.x;
          if (p.y < minY) minY = p.y;
        }
        const maxRing = ringRadii.length > 0 ? ringRadii[ringRadii.length - 1] : 0;
        if (maxRing > 0) {
          minX = Math.min(minX, -maxRing - 16);
          minY = Math.min(minY, -maxRing - 16);
        }

        const PAD = 48;
        const shiftX = -minX + PAD;
        const shiftY = -minY + PAD;
        const positions = new Map();
        let maxX = 0, maxY = 0;
        for (const n of nodes) {
          const p = coords.get(n.id);
          const x = Math.round((p.x + shiftX) * 10) / 10;
          const y = Math.round((p.y + shiftY) * 10) / 10;
          positions.set(n.id, { x, y, w: NODE_W, h: NODE_H });
          if (x + NODE_W > maxX) maxX = x + NODE_W;
          if (y + NODE_H > maxY) maxY = y + NODE_H;
        }
        const backdrops = ringRadii.map((r) => ({
          type: "ring",
          cx: Math.round(shiftX * 10) / 10,
          cy: Math.round(shiftY * 10) / 10,
          r: Math.round(r * 10) / 10,
        }));
        if (maxRing > 0) {
          maxX = Math.max(maxX, shiftX + maxRing + 16);
          maxY = Math.max(maxY, shiftY + maxRing + 16);
        }
        return {
          positions,
          backdrops,
          width: Math.max(680, maxX + PAD),
          height: Math.max(320, maxY + PAD),
        };
      }

      function layoutLanes(nodes, edges, depthInfo) {
        const LANE_DEFS = [
          { key: "baseline", label: "Baseline", cls: "lane-baseline" },
          { key: "prs", label: "Open PRs", cls: "lane-prs" },
          { key: "branches", label: "Open Branches", cls: "lane-branches" },
          { key: "integration", label: "Integration Targets", cls: "lane-integration" },
          { key: "private", label: (state && state.private_label) || "Private Zone", cls: "lane-private" },
        ];
        const buckets = new Map(LANE_DEFS.map((d) => [d.key, []]));
        for (const n of nodes) {
          if (n.private) {
            buckets.get("private").push(n);
          } else if (n.kind === "base" || n.kind === "tag") {
            buckets.get("baseline").push(n);
          } else if (n.kind === "integration") {
            buckets.get("integration").push(n);
          } else if (isOpenPr(n)) {
            buckets.get("prs").push(n);
          } else {
            buckets.get("branches").push(n);
          }
        }

        const activeLanes = LANE_DEFS.filter((d) => buckets.get(d.key).length > 0);
        const MAX_PER_ROW = 8;
        const PAD_X = 28;
        const PAD_Y = 24;
        const LANE_PAD_X = 18;
        const LANE_HEADER_H = 28;
        const LANE_PAD_BOTTOM = 16;
        const LANE_GAP_Y = 18;
        const GAP_X = 48;
        const GAP_Y = 20;

        // First measure widest lane so all swimlane bands align neatly.
        let maxCols = 1;
        for (const lane of activeLanes) {
          const list = buckets.get(lane.key);
          list.sort((a, b) => {
            const da = depthInfo.col.get(a.id) || 0;
            const db = depthInfo.col.get(b.id) || 0;
            if (da !== db) return da - db;
            return compareNodesStable(a, b);
          });
          const cols = Math.min(MAX_PER_ROW, list.length);
          if (cols > maxCols) maxCols = cols;
        }
        const bandW = Math.max(
          580,
          LANE_PAD_X * 2 + maxCols * NODE_W + Math.max(0, maxCols - 1) * GAP_X
        );

        const positions = new Map();
        const backdrops = [];
        let cursorY = PAD_Y;
        let maxX = PAD_X + bandW;

        for (const lane of activeLanes) {
          const list = buckets.get(lane.key);
          const rows = Math.ceil(list.length / MAX_PER_ROW);
          const bandH = LANE_HEADER_H + rows * NODE_H + Math.max(0, rows - 1) * GAP_Y + LANE_PAD_BOTTOM;
          backdrops.push({
            type: "lane",
            key: lane.key,
            label: lane.label,
            cls: lane.cls,
            x: PAD_X,
            y: cursorY,
            w: bandW,
            h: bandH,
          });
          list.forEach((n, idx) => {
            const r = Math.floor(idx / MAX_PER_ROW);
            const c = idx % MAX_PER_ROW;
            const x = PAD_X + LANE_PAD_X + c * (NODE_W + GAP_X);
            const y = cursorY + LANE_HEADER_H + r * (NODE_H + GAP_Y);
            positions.set(n.id, { x, y, w: NODE_W, h: NODE_H });
            if (x + NODE_W > maxX) maxX = x + NODE_W;
          });
          cursorY += bandH + LANE_GAP_Y;
        }

        return {
          positions,
          backdrops,
          width: Math.max(680, maxX + PAD_X),
          height: Math.max(320, cursorY + PAD_Y),
        };
      }

      function computeDagLayout(nodes, edges, mode) {
        const activeMode = VALID_LAYOUTS.includes(mode) ? mode : "layered-lr";
        const depthInfo = computeTopologicalDepths(nodes, edges);
        if (activeMode === "layered-tb") return layoutLayeredTB(nodes, edges, depthInfo);
        if (activeMode === "force") return layoutForce(nodes, edges, depthInfo);
        if (activeMode === "radial") return layoutRadial(nodes, edges, depthInfo);
        if (activeMode === "lanes") return layoutLanes(nodes, edges, depthInfo);
        return layoutLayeredLR(nodes, edges, depthInfo);
      }

      function rectBorderAnchor(p, targetX, targetY) {
        const cx = p.x + p.w / 2;
        const cy = p.y + p.h / 2;
        const dx = targetX - cx;
        const dy = targetY - cy;
        if (Math.abs(dx) < 1e-4 && Math.abs(dy) < 1e-4) {
          return { x: p.x + p.w, y: cy };
        }
        const hw = p.w / 2 + 2;
        const hh = p.h / 2 + 2;
        const tx = Math.abs(dx) > 1e-6 ? hw / Math.abs(dx) : Infinity;
        const ty = Math.abs(dy) > 1e-6 ? hh / Math.abs(dy) : Infinity;
        const t = Math.min(tx, ty);
        return { x: cx + dx * t, y: cy + dy * t };
      }

      function computeEdgePath(p1, p2, mode) {
        const cx1 = p1.x + p1.w / 2;
        const cy1 = p1.y + p1.h / 2;
        const cx2 = p2.x + p2.w / 2;
        const cy2 = p2.y + p2.h / 2;

        if (mode === "layered-tb") {
          if (p2.y >= p1.y + p1.h - 12) {
            const x1 = cx1, y1 = p1.y + p1.h;
            const x2 = cx2, y2 = p2.y;
            const dy = Math.max(36, Math.abs(y2 - y1) * 0.5);
            return `M ${x1.toFixed(1)} ${y1.toFixed(1)} C ${x1.toFixed(1)} ${(y1 + dy).toFixed(1)}, ${x2.toFixed(1)} ${(y2 - dy).toFixed(1)}, ${x2.toFixed(1)} ${y2.toFixed(1)}`;
          }
          if (p1.y >= p2.y + p2.h - 12) {
            const x1 = cx1, y1 = p1.y;
            const x2 = cx2, y2 = p2.y + p2.h;
            const dy = Math.max(36, Math.abs(y2 - y1) * 0.5);
            return `M ${x1.toFixed(1)} ${y1.toFixed(1)} C ${x1.toFixed(1)} ${(y1 - dy).toFixed(1)}, ${x2.toFixed(1)} ${(y2 + dy).toFixed(1)}, ${x2.toFixed(1)} ${y2.toFixed(1)}`;
          }
        }

        if (mode === "layered-lr" || mode === "lanes") {
          if (p2.x >= p1.x + p1.w - 12) {
            const x1 = p1.x + p1.w, y1 = cy1;
            const x2 = p2.x, y2 = cy2;
            const dx = Math.max(40, Math.abs(x2 - x1) * 0.5);
            return `M ${x1.toFixed(1)} ${y1.toFixed(1)} C ${(x1 + dx).toFixed(1)} ${y1.toFixed(1)}, ${(x2 - dx).toFixed(1)} ${y2.toFixed(1)}, ${x2.toFixed(1)} ${y2.toFixed(1)}`;
          }
          if (p1.x >= p2.x + p2.w - 12) {
            const x1 = p1.x, y1 = cy1;
            const x2 = p2.x + p2.w, y2 = cy2;
            const dx = Math.max(40, Math.abs(x2 - x1) * 0.5);
            return `M ${x1.toFixed(1)} ${y1.toFixed(1)} C ${(x1 - dx).toFixed(1)} ${y1.toFixed(1)}, ${(x2 + dx).toFixed(1)} ${y2.toFixed(1)}, ${x2.toFixed(1)} ${y2.toFixed(1)}`;
          }
          if (cy2 >= cy1) {
            const x1 = cx1, y1 = p1.y + p1.h;
            const x2 = cx2, y2 = p2.y;
            const dy = Math.max(32, Math.abs(y2 - y1) * 0.5);
            return `M ${x1.toFixed(1)} ${y1.toFixed(1)} C ${x1.toFixed(1)} ${(y1 + dy).toFixed(1)}, ${x2.toFixed(1)} ${(y2 - dy).toFixed(1)}, ${x2.toFixed(1)} ${y2.toFixed(1)}`;
          }
          const x1 = cx1, y1 = p1.y;
          const x2 = cx2, y2 = p2.y + p2.h;
          const dy = Math.max(32, Math.abs(y2 - y1) * 0.5);
          return `M ${x1.toFixed(1)} ${y1.toFixed(1)} C ${x1.toFixed(1)} ${(y1 - dy).toFixed(1)}, ${x2.toFixed(1)} ${(y2 + dy).toFixed(1)}, ${x2.toFixed(1)} ${y2.toFixed(1)}`;
        }

        // Force & radial (and fallback): clean border-to-border curved Bézier.
        const a1 = rectBorderAnchor(p1, cx2, cy2);
        const a2 = rectBorderAnchor(p2, cx1, cy1);
        const dx = a2.x - a1.x;
        const dy = a2.y - a1.y;
        const dist = Math.max(1, Math.hypot(dx, dy));
        const curve = Math.min(28, dist * 0.1);
        const nx = -dy / dist;
        const ny = dx / dist;
        const c1x = a1.x + dx * 0.35 + nx * curve;
        const c1y = a1.y + dy * 0.35 + ny * curve;
        const c2x = a1.x + dx * 0.65 + nx * curve;
        const c2y = a1.y + dy * 0.65 + ny * curve;
        return `M ${a1.x.toFixed(1)} ${a1.y.toFixed(1)} C ${c1x.toFixed(1)} ${c1y.toFixed(1)}, ${c2x.toFixed(1)} ${c2y.toFixed(1)}, ${a2.x.toFixed(1)} ${a2.y.toFixed(1)}`;
      }

      function renderDag(nodes) {
        if (activeNodeDrag) {
          pendingDagRender = true;
          return;
        }
        const viewport = $("dag-viewport");
        const emptyEl = $("dag-empty");
        // In PRs Only mode, include base node as DAG anchor when PR nodes are present.
        let dagNodes = nodes;
        if (viewMode === "prs" && nodes.length > 0) {
          const baseNode = state.nodes.find((n) => n.kind === "base");
          if (baseNode && !nodes.some((n) => n.id === baseNode.id)) {
            dagNodes = [baseNode, ...nodes];
          }
        }
        const visibleIds = new Set(dagNodes.map((n) => n.id));
        const visibleEdges = (state.edges || []).filter((e) => visibleIds.has(e.from) && visibleIds.has(e.to));
        const hasActivePath = Boolean(selectedNodeId && visibleIds.has(selectedNodeId));
        const depPath = hasActivePath
          ? computeDependencyPath(selectedNodeId, visibleEdges)
          : { ancestors: new Set(), descendants: new Set(), activeNodes: new Set(), activeEdgeKeys: new Set() };
        $("dag-meta").textContent = hasActivePath
          ? `${dagNodes.length} nodes · ${visibleEdges.length} edges · path: ${depPath.activeNodes.size} nodes`
          : `${dagNodes.length} nodes · ${visibleEdges.length} edges`;

        if (dagNodes.length === 0) {
          viewport.innerHTML = "";
          currentPositions = new Map();
          currentBackdropsBounds = null;
          emptyEl.textContent = viewMode === "prs"
            ? "No open pull requests match current filters."
            : "No streams match current filters.";
          emptyEl.classList.remove("hidden");
          applyTransform();
          return;
        }
        emptyEl.classList.add("hidden");

        const layout = computeDagLayout(dagNodes, visibleEdges, layoutMode);

        // Apply dragged unpinned positions and locked board pins (lockedPins take precedence).
        for (const n of dagNodes) {
          const p = layout.positions.get(n.id);
          if (!p) continue;
          const locked = lockedPins[n.id];
          const dragged = pinnedPos[n.id];
          if (locked && typeof locked.x === "number" && typeof locked.y === "number") {
            p.x = locked.x;
            p.y = locked.y;
          } else if (dragged && typeof dragged.x === "number" && typeof dragged.y === "number") {
            p.x = dragged.x;
            p.y = dragged.y;
          }
        }
        currentPositions = layout.positions;
        updateResetLayoutButton();

        let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
        for (const p of layout.positions.values()) {
          minX = Math.min(minX, p.x);
          minY = Math.min(minY, p.y);
          maxX = Math.max(maxX, p.x + p.w);
          maxY = Math.max(maxY, p.y + p.h);
        }

        let html = "";
        let bgMinX = Infinity, bgMinY = Infinity, bgMaxX = -Infinity, bgMaxY = -Infinity;

        // Render layout-specific backdrops (radial guide rings or horizontal swimlanes).
        for (const bg of (layout.backdrops || [])) {
          if (bg.type === "ring") {
            html += `<circle class="radial-ring" cx="${bg.cx}" cy="${bg.cy}" r="${bg.r}"></circle>`;
            bgMinX = Math.min(bgMinX, bg.cx - bg.r - 12);
            bgMinY = Math.min(bgMinY, bg.cy - bg.r - 12);
            bgMaxX = Math.max(bgMaxX, bg.cx + bg.r + 12);
            bgMaxY = Math.max(bgMaxY, bg.cy + bg.r + 12);
          } else if (bg.type === "lane") {
            html += `<rect class="swimlane-band ${esc(bg.cls)}" x="${bg.x}" y="${bg.y}" width="${bg.w}" height="${bg.h}"></rect>`;
            html += `<text class="swimlane-label ${esc(bg.cls)}" x="${bg.x + 14}" y="${bg.y + 18}">${esc(bg.label.toUpperCase())}</text>`;
            bgMinX = Math.min(bgMinX, bg.x);
            bgMinY = Math.min(bgMinY, bg.y);
            bgMaxX = Math.max(bgMaxX, bg.x + bg.w);
            bgMaxY = Math.max(bgMaxY, bg.y + bg.h);
          }
        }

        // Private zone highlight box if any visible node is private (skip in lanes mode which has a dedicated Private Zone lane).
        const privNodes = layoutMode === "lanes" ? [] : dagNodes.filter((n) => n.private);
        if (privNodes.length > 0) {
          let pMinX = Infinity, pMinY = Infinity, pMaxX = -Infinity, pMaxY = -Infinity;
          for (const n of privNodes) {
            const p = layout.positions.get(n.id);
            if (!p) continue;
            pMinX = Math.min(pMinX, p.x);
            pMinY = Math.min(pMinY, p.y);
            pMaxX = Math.max(pMaxX, p.x + p.w);
            pMaxY = Math.max(pMaxY, p.y + p.h);
          }
          if (isFinite(pMinX)) {
            const pad = 16;
            const zx = pMinX - pad;
            const zy = pMinY - pad - 14;
            const zw = (pMaxX - pMinX) + pad * 2;
            const zh = (pMaxY - pMinY) + pad * 2 + 14;
            bgMinX = Math.min(bgMinX, zx);
            bgMinY = Math.min(bgMinY, zy);
            bgMaxX = Math.max(bgMaxX, zx + zw);
            bgMaxY = Math.max(bgMaxY, zy + zh);
            const privDimmed = hasActivePath && !privNodes.some((n) => depPath.activeNodes.has(n.id));
            html += `<rect id="dag-private-zone" class="private-zone${privDimmed ? " path-dimmed" : ""}" x="${zx}" y="${zy}" width="${zw}" height="${zh}"></rect>`;
            html += `<text id="dag-private-label" x="${zx + 10}" y="${zy + 13}" fill="var(--amber)" font-size="11" font-weight="700" font-family="var(--mono)"${privDimmed ? ' opacity="0.22"' : ""}>${esc((state.private_label || "PRIVATE TRACK").toUpperCase())}</text>`;
          }
        }

        currentBackdropsBounds = isFinite(bgMinX)
          ? { minX: bgMinX, minY: bgMinY, maxX: bgMaxX, maxY: bgMaxY }
          : null;
        if (currentBackdropsBounds) {
          minX = Math.min(minX, currentBackdropsBounds.minX);
          minY = Math.min(minY, currentBackdropsBounds.minY);
          maxX = Math.max(maxX, currentBackdropsBounds.maxX);
          maxY = Math.max(maxY, currentBackdropsBounds.maxY);
        }

        if (isFinite(minX)) {
          dagBounds = { minX, minY, maxX, maxY };
        } else {
          dagBounds = { minX: 0, minY: 0, maxX: layout.width, maxY: layout.height };
        }

        // Curved cubic Bézier edges with data-from/data-to for real-time drag updates.
        for (const e of visibleEdges) {
          const p1 = layout.positions.get(e.from);
          const p2 = layout.positions.get(e.to);
          if (!p1 || !p2) continue;
          const d = computeEdgePath(p1, p2, layoutMode);
          const edgeOnPath = hasActivePath && depPath.activeEdgeKeys.has(e.from + "\0" + e.to);
          const cls = [
            "dag-edge",
            e.merged ? "merged" : "",
            (e.kind === "target" && !e.merged) ? "pending-target" : "",
            hasActivePath ? (edgeOnPath ? "path-active" : "path-dimmed") : "",
          ].filter(Boolean).join(" ");
          const marker = edgeOnPath
            ? (e.merged ? "url(#arrow-merged)" : "url(#arrow-active)")
            : (e.merged ? "url(#arrow-merged)" : "url(#arrow-default)");
          html += `<path class="${cls}" data-from="${esc(e.from)}" data-to="${esc(e.to)}" d="${d}" marker-end="${marker}"></path>`;
        }

        // Nodes.
        for (const n of dagNodes) {
          const p = layout.positions.get(n.id);
          if (!p) continue;
          const hasPr = Boolean(n.has_pr);
          const prText = prBadgeText(n);
          const nodeOnPath = hasActivePath && depPath.activeNodes.has(n.id);
          const readiness = computeMergeReadiness(n);
          const isLocked = isNodeLockedPinned(n.id);
          const isPinned = Boolean(pinnedPos[n.id]) || isLocked;
          const cls = [
            "dag-node",
            n.id === selectedNodeId ? "selected" : "",
            isLocked ? "is-locked-pin" : "",
            isPinned ? "is-pinned" : "",
            hasActivePath ? (nodeOnPath ? "path-active" : "path-dimmed") : "",
            hasPr ? "has-pr" : "",
            n.pr_draft ? "is-draft" : "",
            n.pr_conflict ? "is-conflict" : "",
            n.private ? "is-private" : "",
            n.merged ? "is-merged" : "",
            (n.status === "failed" || (n.verify && n.verify.status === "FAIL")) ? "is-failed" : "",
          ].filter(Boolean).join(" ");

          const dotColor = n.status === "failed" || n.pr_conflict ? "var(--red)"
            : n.merged ? "var(--green)"
            : hasPr && !n.pr_draft ? "var(--purple)"
            : n.status === "dirty" || n.status === "blocked" || n.pr_draft ? "var(--amber)"
            : n.kind === "base" ? "var(--text-muted)"
            : "var(--accent)";

          const maxLabelLen = prText ? 16 : 26;
          const label = n.label.length > maxLabelLen ? n.label.slice(0, maxLabelLen - 1) + "…" : n.label;
          const abText = n.kind === "base" ? "BASE" : `+${n.ahead}/-${n.behind}`;
          const verSt = n.verify ? n.verify.status : "IDLE";
          const verColor = verSt === "PASS" ? "var(--green)"
            : verSt === "FAIL" ? "var(--red)"
            : verSt === "RUNNING" ? "var(--accent)"
            : "var(--text-muted)";

          const agBadge = n.agent ? n.agent.badge : "";
          const agColor = n.agent ? n.agent.color : "var(--border-strong)";

          const prPillW = prText ? Math.min(82, Math.max(48, prText.length * 6.6 + 12)) : 0;
          const prPillX = p.w - prPillW - 8;
          const prPillColor = n.pr_conflict ? "var(--red)" : n.pr_draft ? "var(--amber)" : "var(--purple)";
          const flagLabel = n.pr_conflict ? "CONFLICT" : (n.pr_draft ? "DRAFT" : "");
          const flagColor = n.pr_conflict ? "var(--red)" : "var(--amber)";
          const flagW = flagLabel ? Math.max(44, flagLabel.length * 6.4 + 10) : 0;
          const flagX = p.w - flagW - 8;
          const readyW = Math.min(p.w - 50, Math.max(66, readiness.label.length * 6.3 + 16));
          const pinBtnX = p.w - 28;
          const pinBtnY = 71;
          const pinFill = isLocked ? "var(--amber)" : "var(--text-muted)";

          html += `
            <g class="${cls}" data-node-id="${esc(n.id)}" transform="translate(${p.x},${p.y})">
              <rect class="node-box" width="${p.w}" height="${p.h}"></rect>
              ${hasPr ? `<rect x="1" y="6" width="4" height="${p.h - 12}" rx="2" fill="${prPillColor}"></rect>` : ""}
              <circle cx="16" cy="20" r="4.5" fill="${dotColor}"></circle>
              <text x="27" y="24" fill="var(--text)" font-size="12.5" font-weight="600" font-family="var(--mono)">${esc(label)}</text>
              ${prText ? `<rect x="${prPillX}" y="9" width="${prPillW}" height="18" rx="5" fill="${prPillColor}" fill-opacity="0.2" stroke="${prPillColor}" stroke-width="1"></rect>
              <text x="${prPillX + prPillW / 2}" y="21.5" text-anchor="middle" fill="${prPillColor}" font-size="10" font-weight="700" font-family="var(--mono)">${esc(prText.length > 10 ? prText.slice(0, 10) : prText)}</text>` : ""}
              <text x="16" y="43" fill="var(--text-muted)" font-size="11" font-family="var(--mono)">${esc(n.sha || "pending")}  ${esc(abText)}${n.dirty_count ? "  *" + n.dirty_count : ""}</text>
              ${flagLabel ? `<rect x="${flagX}" y="31" width="${flagW}" height="15" rx="4" fill="${flagColor}" fill-opacity="0.18" stroke="${flagColor}" stroke-width="1"></rect>
              <text x="${flagX + flagW / 2}" y="41.5" text-anchor="middle" fill="${flagColor}" font-size="9" font-weight="700" font-family="var(--mono)">${esc(flagLabel)}</text>` : ""}
              ${agBadge ? `<rect x="16" y="51" width="${Math.max(44, agBadge.length * 7 + 12)}" height="17" rx="5" fill="${esc(agColor)}" fill-opacity="0.2" stroke="${esc(agColor)}" stroke-width="1"></rect>
              <text x="22" y="63" fill="${esc(agColor)}" font-size="10" font-weight="700" font-family="var(--mono)">${esc(agBadge)}</text>` : ""}
              ${verSt !== "IDLE" ? `<text x="${p.w - 10}" y="63" text-anchor="end" fill="${verColor}" font-size="10.5" font-weight="700" font-family="var(--mono)">${esc(verSt)}</text>` : ""}
              <rect class="merge-readiness-pill" data-readiness="${esc(readiness.key)}" x="16" y="72" width="${readyW}" height="17" rx="5" fill="${readiness.color}" fill-opacity="0.18" stroke="${readiness.color}" stroke-width="1"></rect>
              <text x="${16 + readyW / 2}" y="83.5" text-anchor="middle" fill="${readiness.color}" font-size="9.5" font-weight="700" font-family="var(--mono)">${esc(readiness.label.toUpperCase())}</text>
              <g class="node-pin-btn" data-pin-node-id="${esc(n.id)}" role="button" aria-label="${isLocked ? "Unpin node from board" : "Pin node to board"}">
                <title>${isLocked ? "Pinned to board (click to unpin)" : "Pin to board (p)"}</title>
                <rect x="${pinBtnX}" y="${pinBtnY}" width="20" height="19" rx="5"></rect>
                <g transform="translate(${pinBtnX + 4}, ${pinBtnY + 3.5}) scale(0.75)">
                  <path d="M9.8 2.2l4 4-1.2 1.2-1.1-.4-2.5 2.5.7 2.2-1 1-2.5-2.5-3.2 3.2-1-1 3.2-3.2L2.7 6.7l1-1 2.2.7 2.5-2.5-.4-1.1z" fill="${pinFill}"></path>
                </g>
              </g>
            </g>
          `;
        }

        viewport.innerHTML = html;

        // Fit once on initial load or when Auto-fit is enabled; otherwise preserve pan/zoom across polls.
        if (!hasInitialFit) {
          hasInitialFit = true;
          fitToView();
        } else if (autoFit) {
          fitToView();
        } else {
          applyTransform();
        }

        // Index rendered edge elements by endpoint for O(degree) live redraw during drag.
        const edgesByNode = new Map();
        viewport.querySelectorAll(".dag-edge").forEach((edgeEl) => {
          const fromId = edgeEl.getAttribute("data-from");
          const toId = edgeEl.getAttribute("data-to");
          if (!fromId || !toId) return;
          const entry = { el: edgeEl, from: fromId, to: toId };
          if (!edgesByNode.has(fromId)) edgesByNode.set(fromId, []);
          edgesByNode.get(fromId).push(entry);
          if (toId !== fromId) {
            if (!edgesByNode.has(toId)) edgesByNode.set(toId, []);
            edgesByNode.get(toId).push(entry);
          }
        });

        function updatePrivateZoneLive() {
          const privRect = $("dag-private-zone");
          const privLbl = $("dag-private-label");
          if (!privRect || privNodes.length === 0) return;
          let pMinX = Infinity, pMinY = Infinity, pMaxX = -Infinity, pMaxY = -Infinity;
          for (const pn of privNodes) {
            const pp = currentPositions.get(pn.id);
            if (!pp) continue;
            pMinX = Math.min(pMinX, pp.x);
            pMinY = Math.min(pMinY, pp.y);
            pMaxX = Math.max(pMaxX, pp.x + pp.w);
            pMaxY = Math.max(pMaxY, pp.y + pp.h);
          }
          if (!isFinite(pMinX)) return;
          const pad = 16;
          const zx = pMinX - pad;
          const zy = pMinY - pad - 14;
          privRect.setAttribute("x", String(zx));
          privRect.setAttribute("y", String(zy));
          privRect.setAttribute("width", String((pMaxX - pMinX) + pad * 2));
          privRect.setAttribute("height", String((pMaxY - pMinY) + pad * 2 + 14));
          if (privLbl) {
            privLbl.setAttribute("x", String(zx + 10));
            privLbl.setAttribute("y", String(zy + 13));
          }
        }

        // Wire compact pin button on SVG node cards.
        viewport.querySelectorAll(".node-pin-btn").forEach((pinEl) => {
          const pinNid = pinEl.getAttribute("data-pin-node-id");
          pinEl.addEventListener("pointerdown", (ev) => {
            ev.stopPropagation();
          });
          pinEl.addEventListener("click", (ev) => {
            ev.stopPropagation();
            togglePinNode(pinNid);
          });
        });

        // Wire drag, click & hover handlers on each node card.
        const tooltip = $("tooltip");
        viewport.querySelectorAll(".dag-node").forEach((el) => {
          const nid = el.getAttribute("data-node-id");

          el.addEventListener("pointerdown", (ev) => {
            if (ev.pointerType === "mouse" && ev.button !== 0) return;
            // Prevent node pointerdown from bubbling to dag-wrap and initiating canvas pan.
            ev.stopPropagation();
            // Locked pinned nodes stay anchored to the board and cannot be moved by accidental drag.
            if (isNodeLockedPinned(nid)) return;
            const pos = currentPositions.get(nid);
            if (!pos) return;
            const drag = {
              nodeId: nid,
              el,
              pointerId: ev.pointerId,
              startClientX: ev.clientX,
              startClientY: ev.clientY,
              origX: pos.x,
              origY: pos.y,
              moved: false,
              connectedEdges: edgesByNode.get(nid) || [],
              isPrivate: el.classList.contains("is-private"),
            };
            activeNodeDrag = drag;

            function onMove(moveEv) {
              if (!activeNodeDrag || moveEv.pointerId !== drag.pointerId) return;
              const dxScreen = moveEv.clientX - drag.startClientX;
              const dyScreen = moveEv.clientY - drag.startClientY;
              if (!drag.moved) {
                if (Math.hypot(dxScreen, dyScreen) < DRAG_THRESHOLD) return;
                drag.moved = true;
                el.classList.add("is-dragging");
                tooltip.style.display = "none";
                if (el.parentNode) el.parentNode.appendChild(el);
                try { el.setPointerCapture(drag.pointerId); } catch (_) {}
              }
              suppressClickUntil = Date.now() + 250;
              const scale = dagView.scale || 1;
              const nextX = Math.round((drag.origX + dxScreen / scale) * 10) / 10;
              const nextY = Math.round((drag.origY + dyScreen / scale) * 10) / 10;
              pos.x = nextX;
              pos.y = nextY;
              pinnedPos[nid] = { x: nextX, y: nextY };
              el.setAttribute("transform", `translate(${nextX},${nextY})`);

              // Redraw connected edges in real time as the node moves.
              for (const edgeRef of drag.connectedEdges) {
                const p1 = currentPositions.get(edgeRef.from);
                const p2 = currentPositions.get(edgeRef.to);
                if (p1 && p2) {
                  edgeRef.el.setAttribute("d", computeEdgePath(p1, p2, layoutMode));
                }
              }
              if (drag.isPrivate) updatePrivateZoneLive();
            }

            function onEnd(endEv) {
              if (endEv.pointerId !== drag.pointerId) return;
              window.removeEventListener("pointermove", onMove);
              window.removeEventListener("pointerup", onEnd);
              window.removeEventListener("pointercancel", onEnd);
              el.classList.remove("is-dragging");
              if (drag.moved) {
                suppressClickUntil = Date.now() + 200;
                el.classList.add("is-pinned");
                try { el.releasePointerCapture(drag.pointerId); } catch (_) {}
                updateDagBoundsFromCurrent();
                updateResetLayoutButton();
              }
              activeNodeDrag = null;
              if (pendingDagRender) {
                pendingDagRender = false;
                renderDag(filteredNodes());
              }
            }

            window.addEventListener("pointermove", onMove);
            window.addEventListener("pointerup", onEnd);
            window.addEventListener("pointercancel", onEnd);
          });

          el.addEventListener("click", (ev) => {
            ev.stopPropagation();
            if (Date.now() < suppressClickUntil) return;
            selectedNodeId = selectedNodeId === nid ? null : nid;
            renderAll();
          });
          el.addEventListener("mouseenter", (ev) => {
            if (activeNodeDrag || $("dag-wrap").classList.contains("is-panning")) return;
            const node = state.nodes.find((x) => x.id === nid);
            if (!node) return;
            const readiness = computeMergeReadiness(node);
            const prLine = node.has_pr
              ? `<div style="margin-top:4px">${renderPrBadgesHtml(node, false)}</div>`
                + (node.pr_title ? `<div style="margin-top:3px;font-weight:500">${esc(node.pr_title)}</div>` : "")
              : "";
            tooltip.innerHTML = `
              <div style="display:flex;align-items:center;justify-content:space-between;gap:8px">
                <span style="font-weight:700;font-family:var(--mono)">${esc(node.label)}</span>
                <span class="badge ${esc(readiness.cls)}">${esc(readiness.label)}</span>
              </div>
              ${prLine}
              <div class="muted" style="margin-top:2px">${esc(node.subject || node.note || "No commit message")}</div>
              <div style="margin-top:4px;font-family:var(--mono);font-size:11px">
                ${esc(node.sha || "-")} · ${esc(node.status)}${node.agent ? " · " + esc(node.agent.label) : ""}
              </div>
            `;
            tooltip.style.display = "block";
            positionTooltip(ev);
          });
          el.addEventListener("mousemove", (ev) => {
            if (activeNodeDrag) {
              tooltip.style.display = "none";
              return;
            }
            positionTooltip(ev);
          });
          el.addEventListener("mouseleave", () => {
            tooltip.style.display = "none";
          });
        });
      }

      function positionTooltip(ev) {
        const tooltip = $("tooltip");
        tooltip.style.left = Math.min(window.innerWidth - 360, ev.clientX + 14) + "px";
        tooltip.style.top = Math.min(window.innerHeight - 120, ev.clientY + 14) + "px";
      }

      function renderInspector() {
        const body = $("inspector-body");
        const node = selectedNodeId ? state.nodes.find((n) => n.id === selectedNodeId) : null;
        if (!node) {
          $("inspector-kind").textContent = "";
          body.innerHTML = '<div class="inspector-empty">Click any node in the DAG or row in the table to inspect commit, worktree, agent, and verification details.</div>';
          return;
        }
        $("inspector-kind").textContent = node.kind + (node.private ? " · private" : "");
        const readiness = computeMergeReadiness(node);
        const nodeById = new Map(state.nodes.map((n) => [n.id, n]));
        const fullPath = computeDependencyPath(node.id, state.edges || []);
        const upNodes = Array.from(fullPath.ancestors).map((id) => nodeById.get(id)).filter(Boolean);
        const downNodes = Array.from(fullPath.descendants).map((id) => nodeById.get(id)).filter(Boolean);

        const renderChipList = (items) => {
          if (items.length === 0) return '<span class="muted" style="font-size:12px">None</span>';
          return `<div class="dep-chips">${items.map((item) => {
            const ir = computeMergeReadiness(item);
            return `<button type="button" class="dep-chip" data-dep-id="${esc(item.id)}" title="${esc(ir.label)}"><span class="dep-chip-dot" style="background:${ir.color}"></span>${esc(item.label)}</button>`;
          }).join("")}</div>`;
        };

        const stagesHtml = (node.verify && node.verify.stages && node.verify.stages.length > 0)
          ? `<div class="stage-list">${node.verify.stages.map((s) => `
              <div class="stage-row">
                <span>${esc(s.name)}</span>
                <span class="${statusClass(s.status)}">${esc(s.status)}${s.secs != null ? " " + s.secs + "s" : ""}</span>
              </div>
            `).join("")}</div>`
          : "";

        const isLocked = isNodeLockedPinned(node.id);
        body.innerHTML = `
          <div class="inspector-node-head">
            <strong style="font-family:var(--mono);font-size:14px">${esc(node.label)}</strong>
            <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;justify-content:flex-end">
              <span class="badge ${esc(readiness.cls)}" data-readiness-badge="${esc(readiness.key)}">${esc(readiness.label)}</span>
              <span class="${statusClass(node.status)}">${esc(node.status)}</span>
            </div>
          </div>
          <div class="inspector-actions">
            <button type="button" class="dag-tool-btn${isLocked ? " is-pinned-btn" : ""}" id="btn-inspector-pin" aria-pressed="${String(isLocked)}" title="${isLocked ? "Unlock node from board (p)" : "Lock node coordinates on board (p)"}">${isLocked ? "Unpin" : "Pin to board"}</button>
            <button type="button" class="dag-tool-btn" id="btn-inspector-home" title="Smoothly center and focus this node in the DAG">Center / Home</button>
          </div>
          <dl class="kv-list">
            <dt>Ref</dt><dd>${esc(node.ref)}</dd>
            ${node.has_pr ? `<dt>PR</dt><dd>${renderPrBadgesHtml(node, false)}</dd>` : ""}
            ${node.pr_title ? `<dt>PR Title</dt><dd class="sans">${esc(node.pr_title)}</dd>` : ""}
            ${node.pr_base ? `<dt>PR Base</dt><dd>${esc(node.pr_base)}</dd>` : ""}
            <dt>SHA</dt><dd>${esc(node.full_sha || node.sha || "-")}</dd>
            <dt>Subject</dt><dd class="sans">${esc(node.subject || "-")}</dd>
            <dt>Author</dt><dd class="sans">${esc(node.author || "-")}</dd>
            <dt>Delta</dt><dd>+${node.ahead} / -${node.behind} (base ${esc(node.merge_base || "-")})</dd>
            <dt>Worktree</dt><dd>${esc(node.worktree || "—")}</dd>
            <dt>Dirty</dt><dd>${node.dirty_count} files</dd>
            <dt>Agent</dt><dd>${node.agent ? `<span class="badge" style="color:${esc(node.agent.color)};border-color:${esc(node.agent.color)}">${esc(node.agent.label)} (${esc(node.agent.source)})</span>` : "—"}</dd>
            <dt>Verify</dt><dd><span class="${statusClass(node.verify.status)}">${esc(node.verify.summary)}</span></dd>
            ${node.note ? `<dt>Note</dt><dd class="sans">${esc(node.note)}</dd>` : ""}
          </dl>
          <div class="dep-section">
            <div>
              <div class="dep-group-label">Upstream (${upNodes.length})</div>
              ${renderChipList(upNodes)}
            </div>
            <div>
              <div class="dep-group-label">Downstream (${downNodes.length})</div>
              ${renderChipList(downNodes)}
            </div>
          </div>
          ${stagesHtml}
        `;

        const pinBtn = $("btn-inspector-pin");
        if (pinBtn) {
          pinBtn.addEventListener("click", () => togglePinNode(node.id));
        }
        const homeBtn = $("btn-inspector-home");
        if (homeBtn) {
          homeBtn.addEventListener("click", () => homeToNode(node.id));
        }

        body.querySelectorAll(".dep-chip").forEach((chip) => {
          chip.addEventListener("click", () => {
            const depId = chip.getAttribute("data-dep-id");
            if (!depId) return;
            selectedNodeId = depId;
            if (!filteredNodes().some((n) => n.id === depId) && viewMode !== "all") {
              setViewMode("all");
              return;
            }
            renderAll();
          });
        });
      }

      function renderWaves() {
        const waves = state.waves || [];
        const panel = $("waves-panel");
        if (waves.length === 0) {
          panel.classList.add("hidden");
          return;
        }
        panel.classList.remove("hidden");
        const pct = state.stats.wave_progress_pct || 0;
        $("waves-pct").textContent = pct + "%";
        $("waves-bar").style.width = pct + "%";
        $("waves-grid").innerHTML = waves.map((w) => `
          <div class="wave-card">
            <div class="wave-card-head">
              <strong>${esc(w.title)}</strong>
              <span class="${statusClass(w.status)}">${esc(w.status)} (${w.done}/${w.total})</span>
            </div>
            <ul class="wave-items">
              ${(w.items || []).map((it) => `
                <li>
                  <span>${esc(it.name)}${it.detail ? ` <span class="muted">— ${esc(it.detail)}</span>` : ""}</span>
                  <span class="${statusClass(it.status)}">${esc(it.status)}</span>
                </li>
              `).join("")}
            </ul>
          </div>
        `).join("");
      }

      function renderMatrix(nodes) {
        const sorted = [...nodes].sort((a, b) => {
          const rank = (n) => {
            if (isOpenPr(n)) return 0;
            if (n.kind !== "base" && !n.merged) return 1;
            if (n.kind === "base") return 2;
            return 3;
          };
          const ra = rank(a);
          const rb = rank(b);
          if (ra !== rb) return ra - rb;
          if (ra === 0 && Boolean(a.pr_draft) !== Boolean(b.pr_draft)) {
            return a.pr_draft ? 1 : -1;
          }
          return (b.committer_ts || 0) - (a.committer_ts || 0);
        });
        $("matrix-count").textContent = `${sorted.length} of ${state.nodes.length} shown`;
        const depPath = selectedNodeId
          ? computeDependencyPath(selectedNodeId, state.edges || [])
          : { ancestors: new Set(), descendants: new Set(), activeNodes: new Set() };
        const tbody = $("matrix-body");
        tbody.innerHTML = sorted.map((n) => {
          const readiness = computeMergeReadiness(n);
          const isSelected = n.id === selectedNodeId;
          const isRelated = !isSelected && (depPath.ancestors.has(n.id) || depPath.descendants.has(n.id));
          const rowCls = [
            n.has_pr ? "has-pr" : "",
            isRelated ? "path-related" : "",
            isSelected ? "selected" : "",
          ].filter(Boolean).join(" ");
          const noteText = n.pr_title || n.note || n.subject || "—";
          return `
          <tr data-node-id="${esc(n.id)}" class="${rowCls}">
            <td class="mono">${esc(n.label)}${n.private ? ' <span class="badge st-blocked">PRIVATE</span>' : ""}${n.dirty_count ? ` <span class="badge st-dirty">*${n.dirty_count}</span>` : ""}</td>
            <td><span class="badge ${esc(readiness.cls)}" data-readiness-badge="${esc(readiness.key)}">${esc(readiness.label)}</span></td>
            <td><span class="${statusClass(n.status)}">${esc(n.status)}</span></td>
            <td class="mono">${esc(n.sha || "-")}</td>
            <td class="mono">${n.kind === "base" ? "BASE" : `+${n.ahead} / -${n.behind}`}</td>
            <td>${n.agent ? `<span class="badge" style="color:${esc(n.agent.color)};border-color:${esc(n.agent.color)}">${esc(n.agent.badge)}</span>` : '<span class="muted">—</span>'}</td>
            <td><span class="${statusClass(n.verify.status)}">${esc(n.verify.summary)}</span></td>
            <td class="mono">${renderPrBadgesHtml(n, true)}</td>
            <td class="wrap${n.pr_title ? "" : " muted"}">${esc(noteText)}</td>
          </tr>
        `;
        }).join("");

        tbody.querySelectorAll("tr").forEach((tr) => {
          tr.addEventListener("click", () => {
            const nid = tr.getAttribute("data-node-id");
            selectedNodeId = selectedNodeId === nid ? null : nid;
            renderAll();
          });
        });
      }

      function renderExtras() {
        const hosts = state.hosts || [];
        const decisions = state.decisions || [];
        const grid = $("extras-grid");
        if (hosts.length === 0 && decisions.length === 0) {
          grid.classList.add("hidden");
          return;
        }
        grid.classList.remove("hidden");

        if (hosts.length > 0) {
          $("hosts-panel").classList.remove("hidden");
          $("hosts-body").innerHTML = hosts.map((h) => `
            <div class="stage-row" style="margin-bottom:6px">
              <span><strong>${esc(h.name)}</strong>${h.role ? " · " + esc(h.role) : ""}${h.note ? " — " + esc(h.note) : ""}</span>
              <span class="${statusClass(h.status || "active")}">${esc(h.status || "active")}</span>
            </div>
          `).join("");
        } else {
          $("hosts-panel").classList.add("hidden");
        }

        if (decisions.length > 0) {
          $("decisions-panel").classList.remove("hidden");
          $("decisions-body").innerHTML = decisions.map((d) => `
            <div style="padding:8px 0;border-bottom:1px solid var(--border)">
              <div style="display:flex;justify-content:space-between;gap:8px">
                <strong>${esc(d.title)}</strong>
                <span class="${statusClass(d.status || "done")}">${esc(d.status || "recorded")}</span>
              </div>
              ${d.summary ? `<div class="muted" style="font-size:12.5px;margin-top:3px">${esc(d.summary)}</div>` : ""}
            </div>
          `).join("");
        } else {
          $("decisions-panel").classList.add("hidden");
        }
      }

      function renderAll() {
        if (!state) return;
        loadLockedPinsIfNeeded();
        renderHeaderAndKpis();
        const nodes = filteredNodes();
        renderDag(nodes);
        renderPinsBar();
        renderInspector();
        renderWaves();
        renderMatrix(nodes);
        renderExtras();
      }

      fetchState(false);
    })();
  </script>
</body>
</html>
"""
