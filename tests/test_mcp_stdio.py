import asyncio
import sys

import pytest

pytest.importorskip("mcp.client")

from mcp import Client
from mcp.client.stdio import StdioServerParameters

from continuvault.storage import MemoryStore


def test_stdio_mcp_server_persists_a_tool_call_across_processes(tmp_path):
    database = tmp_path / "stdio.sqlite3"

    async def exercise_client():
        server = StdioServerParameters(
            command=sys.executable,
            args=[
                "-m",
                "continuvault.cli",
                "--database",
                str(database),
                "mcp",
                "serve",
            ],
        )
        async with Client(server) as client:
            listed = await client.list_tools()
            assert "memory_add" in {item.name for item in listed.tools}
            result = await client.call_tool("memory_add", {"content": "Synthetic stdio marker"})
            assert result.is_error is False

    asyncio.run(exercise_client())

    store = MemoryStore(database)
    try:
        assert store.search("Synthetic stdio marker")[0].content == "Synthetic stdio marker"
    finally:
        store.close()
