"""AutoSort engine: plan, apply (journaled) and undo file moves. Stdlib only."""
from __future__ import annotations

import json
import os
import shutil
import time
import uuid
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path

HISTORY_DIR = ".autosort"

CATEGORIES: dict[str, set[str]] = {
    "Images": {"jpg", "jpeg", "png", "gif", "bmp", "webp", "tiff", "svg", "heic"},
    "Documents": {"pdf", "doc", "docx", "txt", "rtf", "odt", "md", "tex"},
    "Spreadsheets": {"xls", "xlsx", "csv", "ods", "tsv"},
    "Presentations": {"ppt", "pptx", "odp", "key"},
    "Audio": {"mp3", "wav", "flac", "aac", "ogg", "m4a"},
    "Video": {"mp4", "mkv", "avi", "mov", "wmv", "webm"},
    "Archives": {"zip", "rar", "7z", "tar", "gz", "bz2", "xz"},
    "Code": {"py", "js", "ts", "java", "c", "cpp", "h", "go", "rs", "html", "css", "json", "yml", "yaml"},
    "Installers": {"exe", "msi", "dmg", "pkg", "deb", "rpm", "apk"},
}
MODES = ("category", "extension", "date", "category-date")


class AutoSortError(Exception):
    pass


@dataclass
class Move:
    src: str
    dst: str


def category_for(path: Path) -> str:
    ext = path.suffix.lower().lstrip(".")
    for cat, exts in CATEGORIES.items():
        if ext in exts:
            return cat
    return "Other"


def _dest_dir(path: Path, mode: str) -> Path:
    if mode == "category":
        return Path(category_for(path))
    if mode == "extension":
        return Path(path.suffix.lower().lstrip(".") or "no_extension")
    month = datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y/%m")
    if mode == "date":
        return Path(month)
    if mode == "category-date":
        return Path(category_for(path)) / month
    raise AutoSortError(f"unknown mode {mode!r}; choose from {MODES}")


def plan(root: str | Path, mode: str = "category", recursive: bool = False) -> list[Move]:
    root = Path(root).resolve()
    if not root.is_dir():
        raise AutoSortError(f"not a directory: {root}")
    if mode not in MODES:
        raise AutoSortError(f"unknown mode {mode!r}; choose from {MODES}")
    files: list[Path] = []
    if recursive:
        for dp, dn, fn in os.walk(root):
            dn[:] = [d for d in dn if d != HISTORY_DIR and not d.startswith(".")]
            files += [Path(dp) / f for f in fn]
    else:
        files = [p for p in root.iterdir() if p.is_file()]
    taken: set[str] = set()
    moves: list[Move] = []
    for f in sorted(files):
        if f.name.startswith("."):
            continue
        target_dir = root / _dest_dir(f, mode)
        if f.parent == target_dir:
            continue  # already in place
        dst = target_dir / f.name
        n = 1
        while dst.exists() or str(dst) in taken:
            dst = target_dir / f"{f.stem} ({n}){f.suffix}"
            n += 1
        taken.add(str(dst))
        moves.append(Move(str(f), str(dst)))
    return moves


def apply(root: str | Path, moves: list[Move]) -> dict:
    """Execute moves and write a journal so the run can be undone."""
    root = Path(root).resolve()
    run_id = time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]
    done: list[Move] = []
    errors: list[dict] = []
    created_dirs: list[str] = []
    for m in moves:
        try:
            dst = Path(m.dst)
            if not dst.parent.exists():
                dst.parent.mkdir(parents=True)
                created_dirs.append(str(dst.parent))
            if dst.exists():
                raise FileExistsError(str(dst))
            shutil.move(m.src, m.dst)
            done.append(m)
        except OSError as e:
            errors.append({"src": m.src, "error": str(e)})
    hist = root / HISTORY_DIR / "history"
    hist.mkdir(parents=True, exist_ok=True)
    (hist / f"{run_id}.json").write_text(
        json.dumps({"run_id": run_id, "root": str(root), "moves": [asdict(m) for m in done],
                    "created_dirs": created_dirs}, indent=2), encoding="utf-8")
    return {"run_id": run_id, "moved": len(done), "errors": errors}


def history(root: str | Path) -> list[dict]:
    hist = Path(root).resolve() / HISTORY_DIR / "history"
    if not hist.is_dir():
        return []
    out = []
    for p in sorted(hist.glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        out.append({"run_id": d["run_id"], "moves": len(d["moves"])})
    return out


def undo(root: str | Path, run_id: str | None = None) -> dict:
    """Reverse a run (default: most recent). Skips files that were changed since."""
    root = Path(root).resolve()
    hist = root / HISTORY_DIR / "history"
    runs = sorted(hist.glob("*.json")) if hist.is_dir() else []
    if not runs:
        raise AutoSortError("no history to undo")
    path = hist / f"{run_id}.json" if run_id else runs[-1]
    if not path.exists():
        raise AutoSortError(f"unknown run id {run_id!r}")
    d = json.loads(path.read_text(encoding="utf-8"))
    restored, skipped = 0, []
    for m in reversed(d["moves"]):
        src, dst = Path(m["src"]), Path(m["dst"])
        if not dst.exists():
            skipped.append({"file": m["dst"], "reason": "missing"})
        elif src.exists():
            skipped.append({"file": m["dst"], "reason": "original path occupied"})
        else:
            src.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(dst), str(src))
            restored += 1
    for cd in sorted(d["created_dirs"], key=len, reverse=True):
        p = Path(cd)
        while p != root and p.is_dir() and not any(p.iterdir()):
            p.rmdir()
            p = p.parent
    path.rename(path.with_suffix(".undone"))
    return {"run_id": d["run_id"], "restored": restored, "skipped": skipped}
