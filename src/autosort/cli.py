from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

from . import core

SAMPLE = Path(__file__).resolve().parents[2] / "examples" / "messy"


def _print(obj, as_json: bool):
    if as_json:
        print(json.dumps(obj, indent=2))


def cmd_sort(a) -> int:
    moves = core.plan(a.folder, a.by, a.recursive)
    root = Path(a.folder).resolve()
    if a.dry_run:
        if a.json:
            _print([m.__dict__ for m in moves], True)
        else:
            for m in moves:
                print(f"{Path(m.src).relative_to(root)}  ->  {Path(m.dst).relative_to(root)}")
            print(f"\n[dry-run] {len(moves)} file(s) would be moved. Nothing changed.")
        return 0
    res = core.apply(root, moves)
    if a.json:
        _print(res, True)
    else:
        print(f"Moved {res['moved']} file(s). Run id: {res['run_id']}")
        for e in res["errors"]:
            print(f"  error: {e['src']}: {e['error']}", file=sys.stderr)
        print(f"Undo with: autosort undo {a.folder}")
    return 1 if res["errors"] else 0


def cmd_history(a) -> int:
    h = core.history(a.folder)
    if a.json:
        _print(h, True)
    else:
        print("\n".join(f"{r['run_id']}  {r['moves']} moves" for r in h) or "No history.")
    return 0


def cmd_undo(a) -> int:
    res = core.undo(a.folder, a.run_id)
    if a.json:
        _print(res, True)
    else:
        print(f"Restored {res['restored']} file(s) from run {res['run_id']}.")
        for s in res["skipped"]:
            print(f"  skipped {s['file']}: {s['reason']}")
    return 0


def cmd_demo(a) -> int:
    src = SAMPLE if SAMPLE.is_dir() else None
    if src is None:
        print("Sample folder not found (examples/messy). Run from a source checkout.", file=sys.stderr)
        return 2
    tmp = Path(tempfile.mkdtemp(prefix="autosort-demo-")).resolve() / "messy"   # resolve: temp dirs are symlinks on macOS, 8.3 short names on Windows
    shutil.copytree(src, tmp)
    print(f"Demo copy: {tmp}\n--- dry run ---")
    core_moves = core.plan(tmp, "category")
    for m in core_moves[:8]:
        print(f"{Path(m.src).name}  ->  {Path(m.dst).relative_to(tmp)}")
    print(f"... {len(core_moves)} planned moves\n--- apply ---")
    res = core.apply(tmp, core_moves)
    print(f"Moved {res['moved']} files (run {res['run_id']})")
    for d in sorted(p.name for p in tmp.iterdir() if p.is_dir() and not p.name.startswith(".")):
        print(f"  {d}/  ({sum(1 for _ in (tmp / d).rglob('*') if _.is_file())} files)")
    print("--- undo ---")
    u = core.undo(tmp)
    print(f"Restored {u['restored']} files")
    shutil.rmtree(tmp.parent, ignore_errors=True)
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="autosort", description="Organize files by type or date. Reversible.")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sort", help="sort files in FOLDER")
    s.add_argument("folder")
    s.add_argument("--by", choices=core.MODES, default="category")
    s.add_argument("--recursive", action="store_true")
    s.add_argument("--dry-run", action="store_true", help="preview only")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_sort)
    h = sub.add_parser("history", help="list past runs")
    h.add_argument("folder")
    h.add_argument("--json", action="store_true")
    h.set_defaults(fn=cmd_history)
    u = sub.add_parser("undo", help="undo latest (or given) run")
    u.add_argument("folder")
    u.add_argument("run_id", nargs="?")
    u.add_argument("--json", action="store_true")
    u.set_defaults(fn=cmd_undo)
    d = sub.add_parser("demo", help="run a self-contained demo on sample files")
    d.set_defaults(fn=cmd_demo)
    a = p.parse_args(argv)
    try:
        return a.fn(a)
    except core.AutoSortError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
