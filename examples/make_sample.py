"""Regenerates examples/messy with small synthetic files (deterministic)."""
import os
import time
from pathlib import Path

out = Path(__file__).parent / "messy"
NAMES = ["holiday.jpg", "beach.PNG", "logo.svg", "invoice_march.pdf", "notes.txt", "resume.docx",
         "budget.xlsx", "sales.csv", "slides.pptx", "song.mp3", "podcast.m4a", "clip.mp4",
         "trailer.mkv", "backup.zip", "logs.tar.gz", "script.py", "app.js", "setup.exe",
         "readme.md", "data.json", "photo (1).jpg", "photo.jpg", "README", "mystery.xyz",
         "report_final.docx", "q1.csv", "q2.csv", "archive.7z", "cover.webp", "tutorial.mov"]
out.mkdir(exist_ok=True)
base = time.mktime((2025, 1, 15, 12, 0, 0, 0, 0, -1))
for i, n in enumerate(NAMES):
    p = out / n
    p.write_text(f"synthetic sample file {n}\n", encoding="utf-8")
    t = base + i * 40 * 86400  # spread over ~3 years
    os.utime(p, (t, t))
print("wrote", len(NAMES), "files to", out)
