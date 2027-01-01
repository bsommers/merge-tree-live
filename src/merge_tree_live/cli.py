"""Command-line interface for merge-tree-live."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import threading
import webbrowser
from typing import Sequence

from . import __version__
from .git_graph import discover_repo_state, resolve_repo_root
from .progress import init_progress, resolve_progress_path, update_stream, update_wave
from .server import create_server

_SUBCOMMANDS = frozenset({"serve", "snapshot", "init-progress", "set-stream", "set-wave"})


def _normalize_argv(argv: Sequence[str]) -> list[str]:
    """Default to `serve` when invoked as `merge-tree-live --repo ...`."""
    args = list(argv)
    if not args:
        return ["serve"]
    first = args[0]
    if first in ("-h", "--help", "-V", "--version"):
        return args
    if first in _SUBCOMMANDS:
        return args
    return ["serve", *args]


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="merge-tree-live",
        description="Live zero-dependency Git branch/worktree/merge-DAG dashboard for multi-agent workflows.",
    )
    parser.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__}")

    sub = parser.add_subparsers(dest="command", required=True)

    # serve
    p_serve = sub.add_parser("serve", help="Run the live HTTP dashboard server (default command)")
    p_serve.add_argument("--repo", default=".", help="Path to git repository (default: .)")
    p_serve.add_argument("--port", type=int, default=8765, help="Port to bind (default: 8765)")
    p_serve.add_argument("--host", default="127.0.0.1", help="Host interface to bind (default: 127.0.0.1)")
    p_serve.add_argument(
        "--interval",
        type=float,
        default=2.5,
        help="Default UI auto-refresh interval in seconds (default: 2.5)",
    )
    p_serve.add_argument("--progress", default=None, help="Path to progress JSON file")
    p_serve.add_argument("--config", default=None, help="Path to optional .merge-tree-live.json config")
    p_serve.add_argument("--days", type=int, default=14, help="Include branches active within N days (default: 14)")
    p_serve.add_argument(
        "--max-branches",
        type=int,
        default=40,
        help="Maximum branches to include (default: 40)",
    )
    p_serve.add_argument("--no-open", action="store_true", help="Do not open browser automatically")
    p_serve.add_argument(
        "--no-github",
        action="store_true",
        help="Disable background GitHub PR discovery via gh",
    )

    # snapshot
    p_snap = sub.add_parser("snapshot", help="Print a one-shot summary or JSON snapshot of repository state")
    p_snap.add_argument("--repo", default=".", help="Path to git repository (default: .)")
    p_snap.add_argument("--progress", default=None, help="Path to progress JSON file")
    p_snap.add_argument("--config", default=None, help="Path to optional .merge-tree-live.json config")
    p_snap.add_argument("--days", type=int, default=14, help="Include branches active within N days (default: 14)")
    p_snap.add_argument("--max-branches", type=int, default=40, help="Maximum branches to include (default: 40)")
    p_snap.add_argument("--json", action="store_true", dest="as_json", help="Emit full JSON state")
    p_snap.add_argument(
        "--no-github",
        action="store_true",
        help="Disable GitHub PR discovery via gh",
    )

    # init-progress
    p_init = sub.add_parser("init-progress", help="Initialize an atomic .merge-tree-progress.json file")
    p_init.add_argument("--repo", default=".", help="Path to git repository (default: .)")
    p_init.add_argument("--progress", default=None, help="Target progress JSON file path")
    p_init.add_argument("--title", default=None, help="Optional dashboard title")
    p_init.add_argument("--force", action="store_true", help="Overwrite existing progress file")

    # set-stream
    p_stream = sub.add_parser("set-stream", help="Upsert a stream entry in the progress JSON atomically")
    p_stream.add_argument("--repo", default=".", help="Path to git repository (default: .)")
    p_stream.add_argument("--progress", default=None, help="Progress JSON file path")
    p_stream.add_argument("--id", required=True, dest="stream_id", help="Stream identifier")
    p_stream.add_argument("--status", default=None, help="Stream status (active, in_progress, merged, blocked, etc.)")
    p_stream.add_argument("--agent", default=None, help="Assigned AI agent (e.g. agy, claude, codex, cursor)")
    p_stream.add_argument("--note", default=None, help="Status note or description")
    p_stream.add_argument("--ref", default=None, help="Git ref/branch associated with this stream")
    p_stream.add_argument("--label", default=None, help="Display label for the stream")
    p_stream.add_argument("--pr", default=None, help="Associated PR number or URL")
    p_stream.add_argument("--target", default=None, help="Target merge node ID")
    p_stream.add_argument("--parent", action="append", default=None, dest="parents", help="Parent node ID (repeatable)")
    priv_group = p_stream.add_mutually_exclusive_group()
    priv_group.add_argument("--private", action="store_true", default=None, help="Mark stream as private track")
    priv_group.add_argument("--public", action="store_true", default=None, help="Mark stream as public track")

    # set-wave
    p_wave = sub.add_parser("set-wave", help="Upsert a wave or wave item in the progress JSON atomically")
    p_wave.add_argument("--repo", default=".", help="Path to git repository (default: .)")
    p_wave.add_argument("--progress", default=None, help="Progress JSON file path")
    p_wave.add_argument("--wave", required=True, help="Wave title")
    p_wave.add_argument("--wave-status", default=None, help="Overall wave status")
    p_wave.add_argument("--item", default=None, help="Wave item name to upsert")
    p_wave.add_argument("--item-status", default=None, help="Wave item status")
    p_wave.add_argument("--detail", default=None, help="Wave item detail text")

    return parser


def _print_text_snapshot(state: dict) -> None:
    repo = state["repo"]
    stats = state["stats"]
    tag_part = f"  tag={repo['latest_tag']}" if repo.get("latest_tag") else ""
    print(f"{state['title']} ({repo['name']})  base={repo['base_ref']} ({repo['base_sha']}){tag_part}")
    pr_part = f"  Open PRs: {stats['open_prs']}" if stats.get("open_prs") else ""
    print(
        f"Nodes: {stats['total_nodes']}  Active: {stats['active_nodes']}  "
        f"Merged: {stats['merged_nodes']}{pr_part}  Dirty: {stats['dirty_worktrees']}  "
        f"Verify: {stats['verify_pass']} pass / {stats['verify_fail']} fail / {stats['verify_running']} running"
    )
    print("-" * 88)
    for node in state["nodes"]:
        ag = node["agent"]["badge"] if node.get("agent") else "-"
        ver = node["verify"]["status"]
        ab = f"+{node['ahead']}/-{node['behind']}" if node["kind"] != "base" else "BASE"
        dirty = f" dirty:{node['dirty_count']}" if node["dirty_count"] else ""
        pr_str = f" PR {node['pr']}" if node.get("pr") else ""
        draft_str = " [DRAFT]" if node.get("pr_draft") else ""
        conflict_str = " [CONFLICT]" if node.get("pr_conflict") else ""
        priv = " [PRIVATE]" if node.get("private") else ""
        print(
            f"{node['status']:<11} {node['label']:<28} {node['sha']:<8} {ab:<9} "
            f"agent={ag:<9} verify={ver:<7}{pr_str}{draft_str}{conflict_str}{dirty}{priv}"
        )


def _cmd_serve(args: argparse.Namespace) -> int:
    server = create_server(
        repo_path=args.repo,
        host=args.host,
        port=args.port,
        interval=args.interval,
        progress_path=args.progress,
        config_path=args.config,
        days=args.days,
        max_branches=args.max_branches,
        enable_github=not args.no_github,
    )
    bound_host, bound_port = server.server_address[:2]
    url = f"http://{bound_host}:{bound_port}/"
    print(f"merge-tree-live listening on {url} (repo: {server.cache.repo_path})")
    if not args.no_open:
        threading.Timer(0.3, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down merge-tree-live.")
    finally:
        server.server_close()
    return 0


def _cmd_snapshot(args: argparse.Namespace) -> int:
    state = discover_repo_state(
        args.repo,
        progress_path=args.progress,
        config_path=args.config,
        days=args.days,
        max_branches=args.max_branches,
        enable_github=not args.no_github,
    )
    if args.as_json:
        print(json.dumps(state, indent=2))
    else:
        _print_text_snapshot(state)
    return 0


def _cmd_init_progress(args: argparse.Namespace) -> int:
    root = resolve_repo_root(args.repo)
    target = Path(args.progress).expanduser().resolve() if args.progress else resolve_progress_path(root)
    try:
        created = init_progress(target, force=args.force, title=args.title)
    except FileExistsError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"Initialized progress file: {created}")
    return 0


def _cmd_set_stream(args: argparse.Namespace) -> int:
    root = resolve_repo_root(args.repo)
    target = Path(args.progress).expanduser().resolve() if args.progress else resolve_progress_path(root)
    private_flag: bool | None = None
    if args.private:
        private_flag = True
    elif args.public:
        private_flag = False
    entry = update_stream(
        target,
        args.stream_id,
        status=args.status,
        agent=args.agent,
        note=args.note,
        ref=args.ref,
        label=args.label,
        private=private_flag,
        parents=args.parents,
        target=args.target,
        pr=args.pr,
    )
    print(json.dumps(entry, indent=2))
    return 0


def _cmd_set_wave(args: argparse.Namespace) -> int:
    root = resolve_repo_root(args.repo)
    target = Path(args.progress).expanduser().resolve() if args.progress else resolve_progress_path(root)
    wave = update_wave(
        target,
        args.wave,
        wave_status=args.wave_status,
        item_name=args.item,
        item_status=args.item_status,
        detail=args.detail,
    )
    print(json.dumps(wave, indent=2))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point returning an integer exit code."""
    parser = _build_parser()
    normalized = _normalize_argv(sys.argv[1:] if argv is None else argv)
    args = parser.parse_args(normalized)

    if args.command == "serve":
        return _cmd_serve(args)
    if args.command == "snapshot":
        return _cmd_snapshot(args)
    if args.command == "init-progress":
        return _cmd_init_progress(args)
    if args.command == "set-stream":
        return _cmd_set_stream(args)
    if args.command == "set-wave":
        return _cmd_set_wave(args)
    parser.error(f"Unknown command: {args.command}")
    return 2
