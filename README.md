# AutoSort — Smart File Organizer

Sort a messy folder by file type, extension, or modification date — with a **dry-run preview, a journal of every run, and one-command undo**. Pure Python standard library, fully offline.

![demo](docs/demo.png)
*Screenshot rendered from the real captured output of `python -m autosort demo`.*

## Install and run (under 3 minutes)

```bash
git clone <repo-url> && cd AutoSort
python -m pip install -e .
python -m autosort demo          # self-contained demo on bundled sample files
```

```bash
autosort sort ~/Downloads --dry-run        # preview
autosort sort ~/Downloads --by category    # apply
autosort history ~/Downloads
autosort undo ~/Downloads                  # restore latest run
```

Modes (`--by`): `category` (default), `extension`, `date` (`YYYY/MM` by modified time), `category-date`. Add `--recursive` to include subfolders, `--json` for machine-readable output.

## Architecture

```mermaid
flowchart LR
  CLI[cli.py] --> Core
  MCP[mcp_server.py optional] --> Core
  subgraph Core[core.py]
    P[plan] --> A[apply + journal]
    A --> J[(.autosort/history/*.json)]
    J --> U[undo]
  end
```

## Safety
- `plan` never touches the disk. `apply` never overwrites: name collisions become `name (1).ext`.
- Every run is journaled in `<folder>/.autosort/history`. `undo` skips (and reports) files you deleted or whose original path is now occupied.
- Hidden files and the `.autosort` folder are ignored.

## Optional MCP server (stdio)
```bash
pip install -e ".[mcp]"
autosort-mcp --allow ~/Downloads        # or AUTOSORT_ALLOWED_DIRS
```
Tools: `preview_sort`, `sort_files` (needs `confirm=true`), `list_history`, `undo_sort` (needs `confirm=true`). Paths outside `--allow` are rejected. Example client config:
```json
{ "mcpServers": { "autosort": { "command": "autosort-mcp", "args": ["--allow", "/home/me/Downloads"] } } }
```
The tool works fully without MCP or any AI assistant.

## Supported formats and limitations
- Category by extension only (about 90 extensions across 9 categories; see `core.CATEGORIES`); content is not inspected.
- Date mode uses file modification time, not EXIF.
- Moves within one volume are fast; cross-volume moves copy data. Undo needs the original paths to still exist or be creatable.
- Symlinks are not specially handled.

## Tests and benchmarks
```bash
python -m pip install -e ".[dev]"     # test dependencies (pytest, mcp)
python -m pytest -q                                  # 15 tests: unit, integration, failure cases, real stdio MCP handshake
python benchmarks/bench.py 5000 --write              # regenerates BENCHMARK_RESULTS.md
```
See [BENCHMARK_RESULTS.md](BENCHMARK_RESULTS.md) for measured results and methodology.

License: MIT
