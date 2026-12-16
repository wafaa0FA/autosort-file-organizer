"""Reproducible benchmark: python benchmarks/bench.py [N_FILES] [--write]

Creates N synthetic files in a temp dir, then measures plan/apply/undo wall time,
peak Python heap (tracemalloc) and round-trip correctness (SHA-256 of every file
identical before sort and after undo). Seeded: results differ only by hardware.
"""
import hashlib
import platform
import random
import shutil
import sys
import tempfile
import time
import tracemalloc
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from autosort import core  # noqa: E402

n = int(next((a for a in sys.argv[1:] if a.isdigit()), 5000))
rng = random.Random(42)
exts = ["jpg", "pdf", "txt", "csv", "mp4", "zip", "py", "docx", "mp3", "xyz", "png", "xlsx"]
root = Path(tempfile.mkdtemp(prefix="autosort-bench-"))
for i in range(n):
    (root / f"file_{i:06d}.{rng.choice(exts)}").write_bytes(rng.randbytes(rng.randint(10, 2048)))


def snap():
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob("*") if p.is_file() and ".autosort" not in p.parts}


before = snap()
tracemalloc.start()
t0 = time.perf_counter(); moves = core.plan(root); t_plan = time.perf_counter() - t0
t0 = time.perf_counter(); res = core.apply(root, moves); t_apply = time.perf_counter() - t0
t0 = time.perf_counter(); u = core.undo(root); t_undo = time.perf_counter() - t0
peak = tracemalloc.get_traced_memory()[1] / 1e6
tracemalloc.stop()
ok = snap() == before
shutil.rmtree(root, ignore_errors=True)

report = f"""# Benchmark results

Run: `python benchmarks/bench.py {n}` on {platform.system()} {platform.release()}, Python {platform.python_version()}, {platform.processor() or platform.machine()}.

| Metric | Value |
|---|---|
| Files | {n} |
| Plan time | {t_plan:.3f} s ({n / t_plan:,.0f} files/s) |
| Apply time | {t_apply:.3f} s ({n / t_apply:,.0f} files/s) |
| Undo time | {t_undo:.3f} s ({n / t_undo:,.0f} files/s) |
| Peak Python heap | {peak:.1f} MB |
| Move errors | {len(res['errors'])} |
| Task completion (moved / planned) | {res['moved']} / {len(moves)} |
| Round-trip integrity (hash of every file identical after undo) | {'PASS' if ok else 'FAIL'} ({u['restored']} restored, {len(u['skipped'])} skipped) |

Methodology: seeded (42) synthetic files, 10 B - 2 KB each, 12 extensions, flat directory, temp dir on the system disk.
Single run; timings include filesystem cache effects and will vary by disk. Heap figure covers Python allocations only (not OS file cache).
"""
print(report)
if "--write" in sys.argv:
    (Path(__file__).resolve().parents[1] / "BENCHMARK_RESULTS.md").write_text(report, encoding="utf-8")
