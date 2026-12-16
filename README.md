# AutoSort — Smart File Organizer

[![CI](https://github.com/wafaa0FA/autosort-file-organizer/actions/workflows/ci.yml/badge.svg)](https://github.com/wafaa0FA/autosort-file-organizer/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE) ![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)

Sort a messy folder by file type, extension, or modification date — with a **dry-run preview, a journal of every run, and one-command undo**. Pure Python standard library, fully offline.

![demo](docs/demo.png)
*Screenshot rendered from the real captured output of `python -m autosort demo`.*

## Install and run (under 3 minutes)

```bash
git clone https://github.com/wafaa0FA/autosort-file-organizer.git && cd autosort-file-organizer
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

### MCP client configuration
Install the package with its MCP extra into the Python your client will use (`python -m pip install -e ".[mcp]"`), then register the server. `python -m autosort.mcp_server` works on Windows, macOS and Linux without relying on PATH.

**Claude Desktop** (`claude_desktop_config.json`):
```json
{
  "mcpServers": {
    "autosort": {
      "command": "python",
      "args": ["-m", "autosort.mcp_server", "--allow", "/path/to/folder"]
    }
  }
}
```
**Claude Code:** `claude mcp add autosort -- python -m autosort.mcp_server --allow /path/to/folder`

Any other stdio MCP client takes the same command and arguments. Use an absolute path to the right interpreter (for example your virtual environment's `python`) if `python` is not the one with AutoSort installed. `--allow` may be repeated; `AUTOSORT_ALLOWED_DIRS` (path-separator list) is an alternative. With no allowed directory the server refuses every path.

**What was verified** (real stdio sessions, see `tests/test_mcp.py`): the server starts, tools are discovered, tools return structured results on the bundled sample data, paths outside the allowed directories are refused with a readable reason and no side effect. `sort_files` and `undo_sort` do nothing unless `confirm=true` (they return a preview instead); `preview_sort` and `list_history` are read-only.

## Supported formats and limitations
- Category by extension only (about 90 extensions across 9 categories; see `core.CATEGORIES`); content is not inspected.
- Date mode uses file modification time, not EXIF.
- Moves within one volume are fast; cross-volume moves copy data. Undo needs the original paths to still exist or be creatable.
- Symlinks are not specially handled.

## Platform support
GitHub Actions installs the package, runs the test suite and runs the demo on **Ubuntu, Windows and macOS** with **Python 3.10, 3.12 and 3.13** (9 jobs) on every push; all 9 jobs passed on the commit that added this section (Ubuntu 16 passed, Windows 16 passed, macOS 16 passed). The CI badge at the top shows the current status. Other Python versions and operating-system releases were not tested.

## Tests and benchmarks
```bash
python -m pip install -e ".[dev]"     # test dependencies (pytest, mcp)
python -m pytest -q                                  # 15 tests: unit, integration, failure cases, real stdio MCP handshake
python benchmarks/bench.py 5000 --write              # regenerates BENCHMARK_RESULTS.md
```
See [BENCHMARK_RESULTS.md](BENCHMARK_RESULTS.md) for measured results and methodology.

License: MIT
