import asyncio
import sys
from pathlib import Path

import pytest

from autosort import mcp_server as m


@pytest.fixture
def allowed(tmp_path):
    m.ALLOWED[:] = [tmp_path.resolve()]
    yield tmp_path
    m.ALLOWED.clear()


def test_outside_allowed_rejected(allowed, tmp_path_factory):
    other = tmp_path_factory.mktemp("other")
    with pytest.raises(PermissionError):
        m.preview_sort(str(other))


def test_no_allowed_dirs_rejected(tmp_path):
    m.ALLOWED.clear()
    with pytest.raises(ValueError):
        m.preview_sort(str(tmp_path))


def test_confirm_required_and_undo(allowed):
    (allowed / "a.jpg").write_text("x")
    assert m.preview_sort(str(allowed))["count"] == 1
    assert m.sort_files(str(allowed))["applied"] is False
    assert (allowed / "a.jpg").exists()
    assert m.sort_files(str(allowed), confirm=True)["moved"] == 1
    assert m.undo_sort(str(allowed))["applied"] is False
    assert m.undo_sort(str(allowed), confirm=True)["restored"] == 1


def test_stdio_server_lists_tools(tmp_path):
    pytest.importorskip("mcp")
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    async def run():
        params = StdioServerParameters(command=sys.executable,
                                       args=["-m", "autosort.mcp_server", "--allow", str(tmp_path)])
        async with stdio_client(params) as (r, w):
            async with ClientSession(r, w) as s:
                await s.initialize()
                tools = await s.list_tools()
                return {t.name for t in tools.tools}

    assert asyncio.run(run()) == {"preview_sort", "sort_files", "list_history", "undo_sort"}


def test_tool_errors_carry_the_reason():
    """mcp 2.x reports only 'Error executing tool X' unless the failure is a ToolError; _safe keeps the real reason visible to clients."""
    import pytest
    from autosort.mcp_server import _safe

    def boom():
        raise PermissionError("/data is outside the authorized directories")
    with pytest.raises(Exception, match="PermissionError: /data is outside the authorized directories"):
        _safe(boom)()
    assert _safe(lambda: 5)() == 5
