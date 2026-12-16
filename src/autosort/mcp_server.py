"""Optional MCP server (stdio). Install with: pip install "autosort[mcp]".

Only directories passed via --allow (or AUTOSORT_ALLOWED_DIRS, os.pathsep separated) are accessible.
Moving files requires confirm=true; previews never modify anything.
"""
from __future__ import annotations

import argparse
import os
from dataclasses import asdict
from pathlib import Path

from . import core

ALLOWED: list[Path] = []


def _check(folder: str) -> Path:
    p = Path(folder).resolve()
    if not ALLOWED:
        raise ValueError("no allowed directories configured (use --allow)")
    for root in ALLOWED:
        if p == root or root in p.parents:
            return p
    raise PermissionError(f"{p} is outside the authorized directories")


def preview_sort(folder: str, by: str = "category", recursive: bool = False) -> dict:
    """Dry-run: list the moves that sort_files would perform. Changes nothing."""
    p = _check(folder)
    moves = core.plan(p, by, recursive)
    return {"count": len(moves), "moves": [asdict(m) for m in moves[:200]], "truncated": len(moves) > 200}


def sort_files(folder: str, by: str = "category", recursive: bool = False, confirm: bool = False) -> dict:
    """Move files into folders. Requires confirm=true. Reversible with undo_sort."""
    p = _check(folder)
    if not confirm:
        return {"applied": False, "message": "Set confirm=true to apply. Use preview_sort first."}
    res = core.apply(p, core.plan(p, by, recursive))
    return {"applied": True, **res}


def list_history(folder: str) -> dict:
    """List past sort runs in a folder."""
    return {"runs": core.history(_check(folder))}


def undo_sort(folder: str, run_id: str | None = None, confirm: bool = False) -> dict:
    """Undo a sort run (default latest). Requires confirm=true."""
    p = _check(folder)
    if not confirm:
        return {"applied": False, "message": "Set confirm=true to undo."}
    return {"applied": True, **core.undo(p, run_id)}


def _safe(fn):
    """Report the real reason a tool failed (e.g. 'outside the authorized directories') instead of a generic error."""
    import functools
    try:
        from mcp.server.fastmcp.exceptions import ToolError
    except ImportError:
        from mcp.server.mcpserver.exceptions import ToolError

    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except ToolError:
            raise
        except Exception as e:  # noqa: BLE001 - deliberately broad: every failure becomes a readable tool error
            raise ToolError(f"{type(e).__name__}: {e}") from None
    return wrapper


def main() -> None:
    try:  # mcp 1.x
        from mcp.server.fastmcp import FastMCP
    except ImportError:  # mcp 2.x renamed it
        from mcp.server.mcpserver import MCPServer as FastMCP

    ap = argparse.ArgumentParser()
    ap.add_argument("--allow", action="append", default=[])
    a = ap.parse_args()
    env = [x for x in os.environ.get("AUTOSORT_ALLOWED_DIRS", "").split(os.pathsep) if x]
    ALLOWED[:] = [Path(x).resolve() for x in a.allow + env]
    mcp = FastMCP("autosort")
    for fn in (preview_sort, sort_files, list_history, undo_sort):
        mcp.tool()(_safe(fn))
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
