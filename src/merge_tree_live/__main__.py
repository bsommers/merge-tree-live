"""Module entry point for `python -m merge_tree_live`."""

from __future__ import annotations

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
