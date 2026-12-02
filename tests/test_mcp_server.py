import asyncio

import pytest

pytest.importorskip("mcp.server")

from mcp.server.mcpserver.exceptions import UnexpectedToolError

from continuvault.mcp_server import build_server
from continuvault.storage import MemoryStore


def test_mcp_server_exposes_local_memory_and_continuity_tools(tmp_path):
    store = MemoryStore(tmp_path / "mcp.sqlite3")
    try:
        server = build_server(store)
        listed = asyncio.run(server.list_tools())
        names = {tool.name for tool in listed}
        assert {"memory_add", "memory_search", "memory_correct", "memory_delete"} <= names
        assert {"project_create", "task_create", "checkpoint_add"} <= names
        assert {"memory_export", "memory_import", "database_health", "backup_create"} <= names
        assert {"error_get", "error_list", "solution_list", "solution_events"} <= names

        added = asyncio.run(server.call_tool("memory_add", {"content": "Synthetic MCP marker"}))
        assert added.is_error is False
        assert added.structured_content["content"] == "Synthetic MCP marker"

        found = asyncio.run(server.call_tool("memory_search", {"query": "Synthetic MCP marker"}))
        assert found.is_error is False
        assert found.structured_content["result"][0]["content"] == "Synthetic MCP marker"
    finally:
        store.close()


def test_mcp_task_status_can_be_updated_to_completed(tmp_path):
    store = MemoryStore(tmp_path / "mcp.sqlite3")
    try:
        server = build_server(store)
        assert "task_update" in {tool.name for tool in asyncio.run(server.list_tools())}
        project = asyncio.run(server.call_tool("project_create", {"name": "Synthetic project"}))
        project_id = project.structured_content["project_id"]
        task = asyncio.run(
            server.call_tool("task_create", {"project_id": project_id, "title": "Synthetic task"})
        )
        task_id = task.structured_content["task_id"]

        updated = asyncio.run(
            server.call_tool("task_update", {"task_id": task_id, "status": "completed"})
        )
        assert updated.is_error is False
        assert updated.structured_content["status"] == "completed"
        listed = asyncio.run(server.call_tool("task_list", {"project_id": project_id}))
        assert listed.structured_content["result"][0]["status"] == "completed"
    finally:
        store.close()


def test_mcp_destructive_tool_requires_matching_confirmation(tmp_path):
    store = MemoryStore(tmp_path / "mcp.sqlite3")
    try:
        server = build_server(store)
        added = asyncio.run(server.call_tool("memory_add", {"content": "Delete marker"}))
        memory_id = added.structured_content["memory_id"]
        with pytest.raises(UnexpectedToolError):
            asyncio.run(
                server.call_tool("memory_delete", {"memory_id": memory_id, "confirmation": "wrong"})
            )
        assert store.get_memory(memory_id).content == "Delete marker"

        result = asyncio.run(
            server.call_tool("memory_delete", {"memory_id": memory_id, "confirmation": memory_id})
        )
        assert result.is_error is False
    finally:
        store.close()


def test_mcp_error_and_solution_retrieval_preserves_verification_state(tmp_path):
    store = MemoryStore(tmp_path / "mcp.sqlite3")
    try:
        server = build_server(store)
        error = store.record_error("Synthetic error", source="test")
        attempted = store.record_solution(error.error_id, "Synthetic unverified attempt")
        verified = store.record_solution(error.error_id, "Synthetic verified resolution")
        store.verify_solution(verified.solution_id, evidence="Synthetic regression test passed")

        listed = asyncio.run(server.call_tool("error_list", {}))
        assert listed.structured_content["result"][0]["error_id"] == error.error_id
        fetched = asyncio.run(server.call_tool("error_get", {"error_id": error.error_id}))
        assert fetched.structured_content["error_id"] == error.error_id

        solutions = asyncio.run(server.call_tool("solution_list", {"error_id": error.error_id}))
        records = {item["solution_id"]: item for item in solutions.structured_content["result"]}
        assert records[attempted.solution_id]["status"] == "attempted"
        assert records[verified.solution_id]["status"] == "verified"
        events = asyncio.run(
            server.call_tool("solution_events", {"solution_id": verified.solution_id})
        )
        assert [item["event_type"] for item in events.structured_content["result"]] == [
            "attempted",
            "verified",
        ]
    finally:
        store.close()
