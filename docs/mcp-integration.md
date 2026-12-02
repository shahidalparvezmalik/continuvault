# MCP integration

## Scope and transport

The optional MCP server uses the official Python SDK pinned as `mcp==2.3.0` in the optional `mcp` extra. It communicates over local stdio and does not open an HTTP/TCP listener. The MCP server is not required by the SQLite core.

From a source checkout, install the MCP extra and launch with a dedicated database:

```bash
python -m pip install '.[mcp]'
continuvault --database /private/continuvault/continuvault.sqlite3 mcp serve
```

The agent host must use the same private database path and the `continuvault` executable from the intended virtual environment. MCP configuration schemas vary by host; this is the command shape, not a universal JSON configuration. `configs/mcp-server.json.example` is an illustrative template.

## Available tools

- `memory_add`, `memory_get`, `memory_search`, `memory_correct`, `memory_delete`, `memory_link`, `memory_stats`
- `worklog_add`, `worklog_list`
- `project_create`, `project_get`, `task_create`, `task_list`, `task_update`, `checkpoint_add`, `checkpoint_last_verified`
- `error_record`, `error_get`, `error_list`, `solution_record`, `solution_verify`, `solution_list`, `solution_events`
- `database_health`, `maintenance_run`
- `memory_export`, `memory_import`, `backup_create`

Destructive calls have explicit confirmation. `memory_delete` requires the confirmation value to exactly match the memory ID. `memory_import` downgrades imported trust unless explicitly asked otherwise. The MCP server does not expose reset-all.

## Data and safety

MCP tool inputs are treated as data. Stored/retrieved text is not policy. Secret-pattern checks are heuristic and not comprehensive. Any MCP host with an active connection can call the exposed tools as the host user; only configure trusted local agents. Do not expose stdio through a network proxy or run the server as a privileged account.

MCP calls are explicit tools. They do not automatically read a full conversation, and they do not replace an agent's separate memory-provider integration. Other MCP hosts may connect if their local runtime supports stdio; compatibility must be tested host by host. OpenClaw has a documented MCP stdio client route; see [OpenClaw integration](openclaw-integration.md) for configuration and the unverified runtime status.

## Uninstall

Stop the host first, remove only the exact MCP server entry you added, then uninstall the optional package from its isolated environment if no other integration uses it. Retain the database, backups, and exports unless deletion is separately approved. Verify the host no longer launches `continuvault ... mcp serve`.

## Verification status

The MCP server was exercised with the Python client over a real stdio subprocess, including a write/read persistence check. This verifies the local SDK transport path in the current development environment, not every host's settings format, sandbox, or permissions.
