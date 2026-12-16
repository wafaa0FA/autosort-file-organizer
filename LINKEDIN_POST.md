My Downloads folder had become a graveyard, and every "organizer" I tried either wanted an account or had no undo. So I built AutoSort.

AutoSort sorts a folder by file category, extension, or modified month. The part I care about most: it is safe. `--dry-run` shows every move first, name collisions never overwrite, and each run is journaled so `autosort undo` puts everything back.

How it works: plan (read-only) -> apply (journaled moves) -> undo (replays the journal in reverse). Standard-library Python, no network, no keys. An optional MCP server lets an AI assistant use it, limited to folders you allow and requiring explicit confirmation before it moves anything.

Measured on my machine (Windows 11, Python 3.13, 5,000 synthetic files, one run):
- Plan: 0.56 s
- Apply: 1.63 s
- Undo: 2.27 s
- Peak Python heap: 7.4 MB
- Round trip: every file's SHA-256 identical after undo, 0 errors

Try it: `python -m autosort demo`

Limits: categories come from extensions only, and dates come from modification time.

Repo: [GitHub URL placeholder]

#Python #Automation #OpenSource #Productivity #CLI
