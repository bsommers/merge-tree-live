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
      flex: 1 1 240px;
      min-width: 180px;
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
    .panel-body {
      padding: 14px;
    }

    .dag-canvas-wrap {
      overflow: auto;
      min-height: 360px;
      max-height: 680px;
      padding: 12px;
      position: relative;
    }
    svg.dag-svg {
      display: block;
      min-width: 100%;
    }
    .dag-node {
      cursor: pointer;
    }
    .dag-node rect.node-box {
      fill: var(--bg-elev);
      stroke: var(--border-strong);
      stroke-width: 1.5;
      rx: 10;
      ry: 10;
      transition: stroke 0.15s, fill 0.15s;
    }
    .dag-node:hover rect.node-box {
      fill: var(--bg-card-hover);
      stroke: var(--accent);
    }
    .dag-node.selected rect.node-box {
      stroke: var(--accent);
      stroke-width: 2.5;
    }
    .dag-node.is-private rect.node-box {
      stroke: var(--amber);
      stroke-dasharray: 5 3;
    }
    .dag-node.is-merged rect.node-box {
      stroke: var(--green);
    }
    .dag-node.is-failed rect.node-box {
      stroke: var(--red);
    }
    .dag-edge {
      fill: none;
      stroke: var(--edge-default);
      stroke-width: 2;
      opacity: 0.85;
    }
    .dag-edge.merged {
      stroke: var(--edge-merged);
      stroke-width: 2.5;
    }
    .dag-edge.pending-target {
      stroke-dasharray: 6 4;
    }
    .private-zone {
      fill: var(--private-bg);
      stroke: var(--private-border);
      stroke-width: 1.5;
      stroke-dasharray: 6 4;
      rx: 12;
      ry: 12;
    }

    .tooltip {
      position: fixed;
      pointer-events: none;
      z-index: 50;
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
    .st-dirty, .st-pending, .st-blocked { background: rgba(245, 158, 11, 0.16); color: var(--amber); border-color: rgba(245, 158, 11, 0.35); }
    .st-failed, .st-fail { background: rgba(239, 68, 68, 0.16); color: var(--red); border-color: rgba(239, 68, 68, 0.35); }
    .st-base, .st-idle, .st-unknown { background: rgba(148, 163, 184, 0.14); color: var(--text-muted); border-color: var(--border); }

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
    tbody tr.selected { background: rgba(56, 189, 248, 0.12); }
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
      <input type="search" id="filter-search" placeholder="Search branches, commits, agents, notes..." />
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
      <label class="checkbox-label">
        <input type="checkbox" id="filter-hide-merged" /> Hide merged
      </label>
      <label class="checkbox-label hidden" id="filter-private-wrap">
        <input type="checkbox" id="filter-private-only" /> Private only
      </label>
    </section>

    <section class="dag-layout">
      <div class="panel">
        <div class="panel-header">
          <h2>Interactive Merge DAG</h2>
          <span class="muted" id="dag-meta" style="font-size:12px"></span>
        </div>
        <div class="dag-canvas-wrap" id="dag-wrap">
          <svg id="dag-svg" class="dag-svg" xmlns="http://www.w3.org/2000/svg"></svg>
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
      let state = null;
      let selectedNodeId = null;
      let paused = false;
      let intervalMs = DEFAULT_INTERVAL;
      let timerId = null;

      const $ = (id) => document.getElementById(id);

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

      for (const id of ["filter-search", "filter-status", "filter-agent", "filter-hide-merged", "filter-private-only"]) {
        $(id).addEventListener("input", renderAll);
        $(id).addEventListener("change", renderAll);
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
        const hideMerged = $("filter-hide-merged").checked;
        const privateOnly = $("filter-private-only").checked;

        return state.nodes.filter((n) => {
          if (hideMerged && n.merged && n.kind !== "base") return false;
          if (privateOnly && !n.private) return false;
          if (st && String(n.status || "").toLowerCase() !== st) return false;
          if (ag && (!n.agent || String(n.agent.id || "").toLowerCase() !== ag)) return false;
          if (q) {
            const hay = [
              n.id, n.label, n.ref, n.sha, n.subject, n.author, n.note, n.pr,
              n.agent ? n.agent.label + " " + n.agent.id : "",
              n.verify ? n.verify.summary : "",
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
        const kpis = [
          { label: "Total Streams", value: s.total_nodes, sub: `${state.repo.worktree_count} worktrees` },
          { label: "Active", value: s.active_nodes, sub: `${s.dirty_worktrees} dirty` },
          { label: "Merged", value: s.merged_nodes, sub: `into base/target` },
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

      function computeDagLayout(nodes, edges) {
        const nodeMap = new Map(nodes.map((n) => [n.id, n]));
        const incoming = new Map(nodes.map((n) => [n.id, []]));
        const outgoing = new Map(nodes.map((n) => [n.id, []]));
        for (const e of edges) {
          if (nodeMap.has(e.from) && nodeMap.has(e.to)) {
            outgoing.get(e.from).push(e.to);
            incoming.get(e.to).push(e.from);
          }
        }

        // Assign column (layer) via topological longest-path depth, respecting explicit lane.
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

        // Group by column, putting non-private above private for clean private-zone highlight.
        const byCol = new Map();
        for (const n of nodes) {
          const c = col.get(n.id) || 0;
          if (!byCol.has(c)) byCol.set(c, []);
          byCol.get(c).push(n);
        }
        const sortedCols = Array.from(byCol.keys()).sort((a, b) => a - b);
        const colIndex = new Map(sortedCols.map((c, idx) => [c, idx]));

        const NODE_W = 228;
        const NODE_H = 74;
        const GAP_X = 88;
        const GAP_Y = 26;
        const PAD_X = 32;
        const PAD_Y = 38;

        const positions = new Map();
        let maxY = 0;
        let maxX = 0;

        for (const c of sortedCols) {
          const list = byCol.get(c);
          list.sort((a, b) => {
            if (Boolean(a.private) !== Boolean(b.private)) return a.private ? 1 : -1;
            if (a.kind === "base") return -1;
            if (b.kind === "base") return 1;
            return (b.committer_ts || 0) - (a.committer_ts || 0);
          });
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
          width: Math.max(680, maxX + PAD_X + 20),
          height: Math.max(320, maxY + PAD_Y + 20),
        };
      }

      function renderDag(nodes) {
        const svg = $("dag-svg");
        const visibleIds = new Set(nodes.map((n) => n.id));
        const visibleEdges = (state.edges || []).filter((e) => visibleIds.has(e.from) && visibleIds.has(e.to));
        $("dag-meta").textContent = `${nodes.length} nodes · ${visibleEdges.length} edges`;

        if (nodes.length === 0) {
          svg.setAttribute("viewBox", "0 0 600 200");
          svg.setAttribute("width", "600");
          svg.setAttribute("height", "200");
          svg.innerHTML = `<text x="300" y="100" text-anchor="middle" fill="var(--text-muted)" font-size="14">No streams match current filters.</text>`;
          return;
        }

        const layout = computeDagLayout(nodes, visibleEdges);
        svg.setAttribute("viewBox", `0 0 ${layout.width} ${layout.height}`);
        svg.setAttribute("width", String(layout.width));
        svg.setAttribute("height", String(layout.height));

        let html = `
          <defs>
            <marker id="arrow-default" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
              <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--edge-default)"></path>
            </marker>
            <marker id="arrow-merged" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
              <path d="M 0 1 L 10 5 L 0 9 z" fill="var(--edge-merged)"></path>
            </marker>
          </defs>
        `;

        // Private zone highlight box if any visible node is private.
        const privNodes = nodes.filter((n) => n.private);
        if (privNodes.length > 0) {
          let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
          for (const n of privNodes) {
            const p = layout.positions.get(n.id);
            if (!p) continue;
            minX = Math.min(minX, p.x);
            minY = Math.min(minY, p.y);
            maxX = Math.max(maxX, p.x + p.w);
            maxY = Math.max(maxY, p.y + p.h);
          }
          if (isFinite(minX)) {
            const pad = 16;
            html += `<rect class="private-zone" x="${minX - pad}" y="${minY - pad - 14}" width="${(maxX - minX) + pad * 2}" height="${(maxY - minY) + pad * 2 + 14}"></rect>`;
            html += `<text x="${minX - pad + 10}" y="${minY - pad - 1}" fill="var(--amber)" font-size="11" font-weight="700" font-family="var(--mono)">${esc((state.private_label || "PRIVATE TRACK").toUpperCase())}</text>`;
          }
        }

        // Curved cubic Bézier edges.
        for (const e of visibleEdges) {
          const p1 = layout.positions.get(e.from);
          const p2 = layout.positions.get(e.to);
          if (!p1 || !p2) continue;
          const x1 = p1.x + p1.w;
          const y1 = p1.y + p1.h / 2;
          const x2 = p2.x;
          const y2 = p2.y + p2.h / 2;
          const dx = Math.max(40, Math.abs(x2 - x1) * 0.5);
          const d = `M ${x1} ${y1} C ${x1 + dx} ${y1}, ${x2 - dx} ${y2}, ${x2} ${y2}`;
          const cls = [
            "dag-edge",
            e.merged ? "merged" : "",
            (e.kind === "target" && !e.merged) ? "pending-target" : "",
          ].filter(Boolean).join(" ");
          const marker = e.merged ? "url(#arrow-merged)" : "url(#arrow-default)";
          html += `<path class="${cls}" d="${d}" marker-end="${marker}"></path>`;
        }

        // Nodes.
        for (const n of nodes) {
          const p = layout.positions.get(n.id);
          if (!p) continue;
          const cls = [
            "dag-node",
            n.id === selectedNodeId ? "selected" : "",
            n.private ? "is-private" : "",
            n.merged ? "is-merged" : "",
            (n.status === "failed" || (n.verify && n.verify.status === "FAIL")) ? "is-failed" : "",
          ].filter(Boolean).join(" ");

          const dotColor = n.status === "failed" ? "var(--red)"
            : n.merged ? "var(--green)"
            : n.status === "dirty" || n.status === "blocked" ? "var(--amber)"
            : n.kind === "base" ? "var(--text-muted)"
            : "var(--accent)";

          const label = n.label.length > 24 ? n.label.slice(0, 22) + "…" : n.label;
          const abText = n.kind === "base" ? "BASE" : `+${n.ahead}/-${n.behind}`;
          const verSt = n.verify ? n.verify.status : "IDLE";
          const verColor = verSt === "PASS" ? "var(--green)"
            : verSt === "FAIL" ? "var(--red)"
            : verSt === "RUNNING" ? "var(--accent)"
            : "var(--text-muted)";

          const agBadge = n.agent ? n.agent.badge : "";
          const agColor = n.agent ? n.agent.color : "var(--border-strong)";

          html += `
            <g class="${cls}" data-node-id="${esc(n.id)}" transform="translate(${p.x},${p.y})">
              <rect class="node-box" width="${p.w}" height="${p.h}"></rect>
              <circle cx="14" cy="18" r="4.5" fill="${dotColor}"></circle>
              <text x="25" y="22" fill="var(--text)" font-size="12.5" font-weight="600" font-family="var(--mono)">${esc(label)}</text>
              <text x="14" y="42" fill="var(--text-muted)" font-size="11" font-family="var(--mono)">${esc(n.sha || "pending")}  ${esc(abText)}${n.dirty_count ? "  *" + n.dirty_count : ""}</text>
              ${agBadge ? `<rect x="14" y="49" width="${Math.max(44, agBadge.length * 7 + 12)}" height="17" rx="5" fill="${esc(agColor)}" fill-opacity="0.2" stroke="${esc(agColor)}" stroke-width="1"></rect>
              <text x="20" y="61" fill="${esc(agColor)}" font-size="10" font-weight="700" font-family="var(--mono)">${esc(agBadge)}</text>` : ""}
              ${verSt !== "IDLE" ? `<text x="${p.w - 12}" y="61" text-anchor="end" fill="${verColor}" font-size="10.5" font-weight="700" font-family="var(--mono)">${esc(verSt)}</text>` : ""}
            </g>
          `;
        }

        svg.innerHTML = html;

        // Wire click & hover handlers.
        const tooltip = $("tooltip");
        svg.querySelectorAll(".dag-node").forEach((el) => {
          const nid = el.getAttribute("data-node-id");
          el.addEventListener("click", () => {
            selectedNodeId = nid;
            renderAll();
          });
          el.addEventListener("mouseenter", (ev) => {
            const node = state.nodes.find((x) => x.id === nid);
            if (!node) return;
            tooltip.innerHTML = `
              <div style="font-weight:700;font-family:var(--mono)">${esc(node.label)}</div>
              <div class="muted" style="margin-top:2px">${esc(node.subject || node.note || "No commit message")}</div>
              <div style="margin-top:4px;font-family:var(--mono);font-size:11px">
                ${esc(node.sha || "-")} · ${esc(node.status)}${node.agent ? " · " + esc(node.agent.label) : ""}
              </div>
            `;
            tooltip.style.display = "block";
            positionTooltip(ev);
          });
          el.addEventListener("mousemove", positionTooltip);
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
        const node = state.nodes.find((n) => n.id === selectedNodeId) || state.nodes[0];
        if (!node) {
          $("inspector-kind").textContent = "";
          body.innerHTML = '<div class="inspector-empty">No node selected.</div>';
          return;
        }
        selectedNodeId = node.id;
        $("inspector-kind").textContent = node.kind + (node.private ? " · private" : "");

        const stagesHtml = (node.verify && node.verify.stages && node.verify.stages.length > 0)
          ? `<div class="stage-list">${node.verify.stages.map((s) => `
              <div class="stage-row">
                <span>${esc(s.name)}</span>
                <span class="${statusClass(s.status)}">${esc(s.status)}${s.secs != null ? " " + s.secs + "s" : ""}</span>
              </div>
            `).join("")}</div>`
          : "";

        body.innerHTML = `
          <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:10px">
            <strong style="font-family:var(--mono);font-size:14px">${esc(node.label)}</strong>
            <span class="${statusClass(node.status)}">${esc(node.status)}</span>
          </div>
          <dl class="kv-list">
            <dt>Ref</dt><dd>${esc(node.ref)}</dd>
            <dt>SHA</dt><dd>${esc(node.full_sha || node.sha || "-")}</dd>
            <dt>Subject</dt><dd class="sans">${esc(node.subject || "-")}</dd>
            <dt>Author</dt><dd class="sans">${esc(node.author || "-")}</dd>
            <dt>Delta</dt><dd>+${node.ahead} / -${node.behind} (base ${esc(node.merge_base || "-")})</dd>
            <dt>Worktree</dt><dd>${esc(node.worktree || "—")}</dd>
            <dt>Dirty</dt><dd>${node.dirty_count} files</dd>
            <dt>Agent</dt><dd>${node.agent ? `<span class="badge" style="color:${esc(node.agent.color)};border-color:${esc(node.agent.color)}">${esc(node.agent.label)} (${esc(node.agent.source)})</span>` : "—"}</dd>
            <dt>Verify</dt><dd><span class="${statusClass(node.verify.status)}">${esc(node.verify.summary)}</span></dd>
            ${node.pr ? `<dt>PR</dt><dd>${esc(node.pr)}</dd>` : ""}
            ${node.note ? `<dt>Note</dt><dd class="sans">${esc(node.note)}</dd>` : ""}
          </dl>
          ${stagesHtml}
        `;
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
        $("matrix-count").textContent = `${nodes.length} of ${state.nodes.length} shown`;
        const tbody = $("matrix-body");
        tbody.innerHTML = nodes.map((n) => `
          <tr data-node-id="${esc(n.id)}" class="${n.id === selectedNodeId ? "selected" : ""}">
            <td class="mono">${esc(n.label)}${n.private ? ' <span class="badge st-blocked">PRIVATE</span>' : ""}${n.dirty_count ? ` <span class="badge st-dirty">*${n.dirty_count}</span>` : ""}</td>
            <td><span class="${statusClass(n.status)}">${esc(n.status)}</span></td>
            <td class="mono">${esc(n.sha || "-")}</td>
            <td class="mono">${n.kind === "base" ? "BASE" : `+${n.ahead} / -${n.behind}`}</td>
            <td>${n.agent ? `<span class="badge" style="color:${esc(n.agent.color)};border-color:${esc(n.agent.color)}">${esc(n.agent.badge)}</span>` : '<span class="muted">—</span>'}</td>
            <td><span class="${statusClass(n.verify.status)}">${esc(n.verify.summary)}</span></td>
            <td class="mono">${esc(n.pr || "—")}</td>
            <td class="wrap muted">${esc(n.note || n.subject || "—")}</td>
          </tr>
        `).join("");

        tbody.querySelectorAll("tr").forEach((tr) => {
          tr.addEventListener("click", () => {
            selectedNodeId = tr.getAttribute("data-node-id");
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
        renderHeaderAndKpis();
        const nodes = filteredNodes();
        renderDag(nodes);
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
