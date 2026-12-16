# Benchmark results

Run: `python benchmarks/bench.py 5000` on Windows 11, Python 3.13.17, Intel64 Family 6 Model 183 Stepping 1, GenuineIntel.

| Metric | Value |
|---|---|
| Files | 5000 |
| Plan time | 0.561 s (8,915 files/s) |
| Apply time | 1.634 s (3,060 files/s) |
| Undo time | 2.266 s (2,207 files/s) |
| Peak Python heap | 7.4 MB |
| Move errors | 0 |
| Task completion (moved / planned) | 5000 / 5000 |
| Round-trip integrity (hash of every file identical after undo) | PASS (5000 restored, 0 skipped) |

Methodology: seeded (42) synthetic files, 10 B - 2 KB each, 12 extensions, flat directory, temp dir on the system disk.
Single run; timings include filesystem cache effects and will vary by disk. Heap figure covers Python allocations only (not OS file cache).
