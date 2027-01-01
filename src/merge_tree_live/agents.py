"""Generic AI coding agent detector and metadata normalizer."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import re
from typing import Any


@dataclass(frozen=True)
class AgentSpec:
    """Canonical metadata and passive detection patterns for an AI coding agent."""

    id: str
    label: str
    badge: str
    color: str
    aliases: tuple[str, ...]
    trailer_patterns: tuple[re.Pattern[str], ...]
    worktree_patterns: tuple[re.Pattern[str], ...]
    branch_prefixes: tuple[str, ...]


def _ci_patterns(*exprs: str) -> tuple[re.Pattern[str], ...]:
    return tuple(re.compile(expr, re.IGNORECASE) for expr in exprs)


KNOWN_AGENTS: tuple[AgentSpec, ...] = (
    AgentSpec(
        id="agy",
        label="Antigravity",
        badge="AGY",
        color="#38bdf8",
        aliases=("antigravity", "agy-cli", "gemini-agy"),
        trailer_patterns=_ci_patterns(
            r"\bantigravity\b",
            r"\bagy\b",
            r"noreply@antigravity",
        ),
        worktree_patterns=_ci_patterns(
            r"(?:^|[/\\])\.gemini(?:[/\\]|$)",
            r"(?:^|[/\\])\.agy(?:[/\\]|$)",
            r"(?:^|[/\\])agy[-_]",
            r"(?:^|[/\\])antigravity[-_/\\]",
        ),
        branch_prefixes=("agy/", "antigravity/"),
    ),
    AgentSpec(
        id="claude",
        label="Claude",
        badge="CLAUDE",
        color="#f97316",
        aliases=("claude-code", "claude_code", "anthropic", "sonnet", "opus"),
        trailer_patterns=_ci_patterns(
            r"\bclaude\b",
            r"noreply@anthropic\.com",
            r"claude-session\s*:",
            r"generated\s+with\s+.*claude",
        ),
        worktree_patterns=_ci_patterns(
            r"(?:^|[/\\])\.claude[/\\]worktrees(?:[/\\]|$)",
            r"(?:^|[/\\])\.claude(?:[/\\]|$)",
            r"(?:^|[/\\])claude[-_]",
        ),
        branch_prefixes=("claude/", "claude-code/"),
    ),
    AgentSpec(
        id="codex",
        label="Codex",
        badge="CODEX",
        color="#10b981",
        aliases=("codex-cli", "openai-codex", "openai"),
        trailer_patterns=_ci_patterns(
            r"\bcodex\b",
            r"noreply@openai\.com",
            r"openai\s+codex",
        ),
        worktree_patterns=_ci_patterns(
            r"(?:^|[/\\])\.codex(?:[/\\]|$)",
            r"(?:^|[/\\])codex[-_]",
        ),
        branch_prefixes=("codex/",),
    ),
    AgentSpec(
        id="cursor",
        label="Cursor",
        badge="CURSOR",
        color="#6366f1",
        aliases=("cursor-agent", "cursor-ai"),
        trailer_patterns=_ci_patterns(
            r"\bcursor\b",
            r"cursoragent@",
            r"noreply@cursor",
        ),
        worktree_patterns=_ci_patterns(
            r"(?:^|[/\\])\.cursor(?:[/\\]|$)",
            r"(?:^|[/\\])cursor[-_]",
        ),
        branch_prefixes=("cursor/",),
    ),
    AgentSpec(
        id="grok",
        label="Grok",
        badge="GROK",
        color="#ec4899",
        aliases=("xai", "grok-code"),
        trailer_patterns=_ci_patterns(
            r"\bgrok\b",
            r"noreply@x\.ai",
        ),
        worktree_patterns=_ci_patterns(
            r"(?:^|[/\\])\.grok(?:[/\\]|$)",
            r"(?:^|[/\\])grok[-_]",
        ),
        branch_prefixes=("grok/",),
    ),
    AgentSpec(
        id="opencode",
        label="OpenCode",
        badge="OPENCODE",
        color="#14b8a6",
        aliases=("open-code",),
        trailer_patterns=_ci_patterns(
            r"\bopencode\b",
            r"open-code",
        ),
        worktree_patterns=_ci_patterns(
            r"(?:^|[/\\])\.opencode(?:[/\\]|$)",
            r"(?:^|[/\\])opencode[-_]",
        ),
        branch_prefixes=("opencode/",),
    ),
    AgentSpec(
        id="pi",
        label="Pi",
        badge="PI",
        color="#eab308",
        aliases=("pi-agent", "pi-cli", "pi-coding"),
        trailer_patterns=_ci_patterns(
            r"(?:agent|co-authored-by|generated-by|x-agent)\s*:\s*pi(?:\b|[-_ ])",
            r"\bpi-agent\b",
            r"\bpi-coding\b",
        ),
        worktree_patterns=_ci_patterns(
            r"(?:^|[/\\])\.pi(?:[/\\]|$)",
            r"(?:^|[/\\])pi-agent[-_/\\]",
        ),
        branch_prefixes=("pi/", "pi-agent/"),
    ),
    AgentSpec(
        id="aider",
        label="Aider",
        badge="AIDER",
        color="#84cc16",
        aliases=("aider-chat",),
        trailer_patterns=_ci_patterns(
            r"\baider\b",
            r"aider@aider\.chat",
        ),
        worktree_patterns=_ci_patterns(
            r"(?:^|[/\\])\.aider(?:[/\\]|$)",
            r"(?:^|[/\\])aider[-_]",
        ),
        branch_prefixes=("aider/",),
    ),
    AgentSpec(
        id="windsurf",
        label="Windsurf",
        badge="WINDSURF",
        color="#06b6d4",
        aliases=("codeium", "cascade"),
        trailer_patterns=_ci_patterns(
            r"\bwindsurf\b",
            r"\bcodeium\b",
        ),
        worktree_patterns=_ci_patterns(
            r"(?:^|[/\\])\.windsurf(?:[/\\]|$)",
            r"(?:^|[/\\])windsurf[-_]",
        ),
        branch_prefixes=("windsurf/",),
    ),
    AgentSpec(
        id="copilot",
        label="Copilot",
        badge="COPILOT",
        color="#a855f7",
        aliases=("github-copilot", "gh-copilot", "copilot-workspace"),
        trailer_patterns=_ci_patterns(
            r"\bcopilot\b",
            r"copilot@github\.com",
            r"198982749\+Copilot@users\.noreply\.github\.com",
        ),
        worktree_patterns=_ci_patterns(
            r"(?:^|[/\\])\.copilot(?:[/\\]|$)",
            r"(?:^|[/\\])copilot[-_]",
        ),
        branch_prefixes=("copilot/",),
    ),
)

_BY_ID: dict[str, AgentSpec] = {spec.id: spec for spec in KNOWN_AGENTS}
_BY_ALIAS: dict[str, AgentSpec] = {}
for _spec in KNOWN_AGENTS:
    _BY_ALIAS[_spec.id] = _spec
    for _alias in _spec.aliases:
        _BY_ALIAS[_alias.lower()] = _spec

_TRAILER_LINE_RE = re.compile(
    r"^\s*(co-authored-by|agent|claude-session|generated-by|x-agent|signed-off-by|tool)\s*:\s*(.+?)\s*$",
    re.IGNORECASE,
)

_CUSTOM_PALETTE = (
    "#f43f5e",
    "#8b5cf6",
    "#0ea5e9",
    "#22c55e",
    "#f59e0b",
    "#ec4899",
    "#6366f1",
    "#14b8a6",
)


def _deterministic_color(name: str) -> str:
    digest = hashlib.sha256(name.encode("utf-8")).digest()
    return _CUSTOM_PALETTE[digest[0] % len(_CUSTOM_PALETTE)]


def _spec_to_dict(spec: AgentSpec, source: str = "explicit") -> dict[str, Any]:
    return {
        "id": spec.id,
        "label": spec.label,
        "badge": spec.badge,
        "color": spec.color,
        "known": True,
        "source": source,
    }


def normalize_agent(name: str | None, source: str = "explicit") -> dict[str, Any] | None:
    """Normalize a known or custom agent identifier to structured metadata."""
    if not name:
        return None
    raw = str(name).strip()
    if not raw:
        return None
    key = raw.lower().replace(" ", "-")
    spec = _BY_ALIAS.get(key)
    if spec is not None:
        return _spec_to_dict(spec, source=source)

    # Check if a compound name starts with a known alias, e.g. "claude/opus" or "codex-1"
    prefix = re.split(r"[/:#\s]+", key, maxsplit=1)[0]
    if prefix in _BY_ALIAS:
        base = _BY_ALIAS[prefix]
        return {
            "id": base.id,
            "label": raw if len(raw) <= 24 else base.label,
            "badge": base.badge,
            "color": base.color,
            "known": True,
            "source": source,
        }

    clean_id = re.sub(r"[^a-z0-9._-]+", "-", key).strip("-") or "custom"
    badge = re.sub(r"[^A-Za-z0-9]+", "", raw).upper()[:8] or "AGENT"
    return {
        "id": clean_id,
        "label": raw,
        "badge": badge,
        "color": _deterministic_color(clean_id),
        "known": False,
        "source": source,
    }


def detect_agent_from_trailers(commit_text: str | None) -> str | None:
    """Detect an AI agent from git commit trailers (Co-Authored-By, Agent, etc.)."""
    if not commit_text:
        return None

    trailer_lines: list[tuple[str, str]] = []
    for line in commit_text.splitlines():
        match = _TRAILER_LINE_RE.match(line)
        if match:
            trailer_lines.append((match.group(1).lower(), match.group(2).strip()))

    # First check explicit Agent: / X-Agent: / Tool: trailers (also supports custom agents).
    for key, val in trailer_lines:
        if key in ("agent", "x-agent", "tool"):
            # Match known agent inside value first.
            for spec in KNOWN_AGENTS:
                if val.lower() == spec.id or val.lower() in spec.aliases:
                    return spec.id
                if any(pat.search(f"{key}: {val}") for pat in spec.trailer_patterns):
                    return spec.id
            # Fall back to the raw custom agent token if present.
            token = val.split()[0].strip("<>(),;") if val.split() else ""
            if token:
                return token
        if key == "claude-session":
            return "claude"

    # Next inspect Co-Authored-By / Generated-By / Signed-off-by trailer lines.
    for key, val in trailer_lines:
        full_line = f"{key}: {val}"
        for spec in KNOWN_AGENTS:
            if any(pat.search(full_line) for pat in spec.trailer_patterns):
                return spec.id

    # Finally check full commit body for well-known generator signatures (skip ambiguous 'pi').
    for spec in KNOWN_AGENTS:
        if spec.id == "pi":
            continue
        if any(pat.search(commit_text) for pat in spec.trailer_patterns):
            return spec.id

    return None


def detect_agent_from_worktree(path: str | None) -> str | None:
    """Detect an AI agent from a worktree filesystem path."""
    if not path:
        return None
    normalized = str(path).replace("\\", "/")
    for spec in KNOWN_AGENTS:
        if any(pat.search(normalized) for pat in spec.worktree_patterns):
            return spec.id
    # Generic convention: /agent-<name>/ or /agents/<name>/
    match = re.search(r"(?:^|/)agents?/([a-zA-Z0-9._-]+)(?:/|$)", normalized)
    if match:
        return match.group(1)
    match = re.search(r"(?:^|/)agent-([a-zA-Z0-9._-]+)(?:/|$)", normalized)
    if match:
        return match.group(1)
    return None


def detect_agent_from_branch(branch: str | None) -> str | None:
    """Detect an AI agent from a conventional branch prefix like `claude/feat`."""
    if not branch:
        return None
    lower = branch.lower()
    if lower.startswith("origin/"):
        lower = lower[len("origin/"):]
    for spec in KNOWN_AGENTS:
        for prefix in spec.branch_prefixes:
            if lower.startswith(prefix):
                return spec.id
    return None


def detect_agent(
    *,
    explicit: str | None = None,
    worktree: str | None = None,
    commit_message: str | None = None,
    branch: str | None = None,
) -> dict[str, Any] | None:
    """Detect and normalize agent metadata with clear precedence."""
    if explicit:
        return normalize_agent(explicit, source="progress")
    wt_hit = detect_agent_from_worktree(worktree)
    if wt_hit:
        return normalize_agent(wt_hit, source="worktree")
    trailer_hit = detect_agent_from_trailers(commit_message)
    if trailer_hit:
        return normalize_agent(trailer_hit, source="trailer")
    branch_hit = detect_agent_from_branch(branch)
    if branch_hit:
        return normalize_agent(branch_hit, source="branch")
    return None


def list_known_agents() -> list[dict[str, Any]]:
    """Return metadata dicts for all built-in known agents."""
    return [_spec_to_dict(spec, source="builtin") for spec in KNOWN_AGENTS]
