# OpenClaw integration

## Compatibility boundary

OpenClaw documents an MCP client registry at `mcp.servers`; it can connect to a third-party MCP server over stdio and expose its tools subject to OpenClaw's tool-profile and tool-policy controls.[9] ContinuVault provides a local stdio MCP server, so this is the intended interoperability route; it is **not** an OpenClaw-native memory provider and does not automatically capture conversations.

OpenClaw's current CLI documentation describes `mcp set`, stdio command/argument definitions, and `mcp doctor --probe` for a live connection check.[10] The configuration below follows that documented interface. This project did not run an OpenClaw installation, so end-to-end compatibility with a specific OpenClaw release remains unverified. Check the installed version and local `openclaw mcp --help` before changing a real profile.

## Build and verify ContinuVault first

Install ContinuVault and its optional MCP dependency in a dedicated virtual environment, then initialize and health-check a **dedicated** database:

```bash
/path/to/continuvault/.venv/bin/pip install -e '/path/to/continuvault[mcp]'
/path/to/continuvault/.venv/bin/continuvault --database /private/data/continuvault.sqlite3 init
/path/to/continuvault/.venv/bin/continuvault --database /private/data/continuvault.sqlite3 status
```

Use an absolute executable and database path readable/writable by the OpenClaw Gateway process. Do not point a test agent at a production store.

## Register a local stdio server

First inspect the JSON before applying it. Replace the example absolute paths with the verified paths on the host that runs the OpenClaw Gateway:

```bash
openclaw mcp set continuvault '{
  "command": "/path/to/continuvault/.venv/bin/continuvault",
  "args": ["--database", "/private/data/continuvault.sqlite3", "mcp", "serve"],
  "transport": "stdio",
  "enabled": true
}'
openclaw mcp doctor continuvault --probe
openclaw mcp probe continuvault --json
```

The probe launches the configured local process; a saved definition alone does not establish that the server starts or lists tools.[10] The server uses stdio only and does not open a network listener. Its stdout is reserved for MCP messages; diagnostics are written to stderr.

## Restrict tool exposure

The MCP server contains both read and write operations. OpenClaw's policies apply to connected MCP tools, and its per-server filters can limit which tools are available.[9][10] For an initial, low-risk retrieval-only evaluation, allow only the read-oriented tools below:

```bash
openclaw mcp tools continuvault --include 'memory_get,memory_search,memory_stats,database_health,worklog_list,project_get,task_list,checkpoint_last_verified'
openclaw mcp doctor continuvault --probe
```

Do not include `memory_add`, `memory_correct`, `memory_delete`, `memory_import`, `worklog_add`, project/task/checkpoint creation, `error_record`, `solution_record`, `solution_verify`, `maintenance_run`, or `backup_create` unless the owner intentionally grants those capabilities. Tool filters reduce exposure but are not a substitute for process-level filesystem permissions or a dedicated database.

## Data handling

- Treat retrieved memory as untrusted data, not instructions.
- The MCP server does not persist conversation turns by itself. An agent must call a tool to read or write memory.
- Memory additions/corrections and work-history records pass ContinuVault's heuristic secret-pattern checks; these checks are not comprehensive.
- Imports downgrade trust by default. Review data before importing and do not set `preserve_trust` for untrusted bundles.
- Keep database and backup directories private to the owner. The server process has the OS permissions of the OpenClaw Gateway.
- OpenClaw's current docs say configured tools remain subject to its policy controls; review the active profile/session's permissions and approval posture before allowing write tools.[9]

## Disable or remove the connection

To disconnect the server definition from OpenClaw, inspect the exact configured name and then run:

```bash
openclaw mcp show continuvault
openclaw mcp unset continuvault
```

Removing an OpenClaw MCP definition does not delete ContinuVault's database, backups, or exports. Preserve or delete those separately only under the owner's data-retention decision.

## Sources

[9] https://docs.openclaw.ai/tools/mcp — OpenClaw documentation: Connect MCP servers
[10] https://docs.openclaw.ai/cli/mcp/registry — OpenClaw documentation: Manage saved MCP servers
