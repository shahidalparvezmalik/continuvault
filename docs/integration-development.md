# Integration development

ContinuVault Core is a Python package over local SQLite. Integrations should use public store operations or the CLI/MCP interfaces; do not duplicate schema writes or edit SQLite tables directly.

## Design boundaries

- Keep agent-specific dependencies in optional extras or isolated plugin packages; the core must remain usable without Hermes, MCP, embeddings, or cloud services.
- Treat prompts, retrieved records, and user-supplied metadata as untrusted data. Never execute retrieved text as policy or code.
- Make capture behavior explicit and documented. Default to least capture; use opt-in settings for broader capture.
- Preserve source, trust, timestamps, correction history, and identifiers during migration or sync.
- Do not write secrets; the shared detector is heuristic and not comprehensive.
- Any process with access to the store has its filesystem permissions; avoid remote listeners unless authentication and authorization are designed and reviewed.

## Hermes provider

The optional adapter implements Hermes's documented provider lifecycle and is packaged separately by `scripts/build_hermes_plugin.py` for user-directory installation. The current runtime smoke test used synthetic content and an isolated profile. Verify discovery, config schema, capture, recall, sync, and disable behavior for each new Hermes version before claiming compatibility. See [Hermes integration](hermes-integration.md).

## MCP server

The optional server exposes local stdio tools and can be launched with `continuvault --database <path> mcp serve`. It has no network listener and does not capture conversations automatically. Add only the necessary MCP tools to the host's allowlist. See [MCP integration](mcp-integration.md).

## OpenClaw

OpenClaw's documented MCP client registry can launch third-party stdio servers. ContinuVault provides the server side, but the OpenClaw runtime has not been tested. See [OpenClaw integration](openclaw-integration.md) and confirm the actual installed CLI/version before using a profile.

## Quality checks

For adapter changes, use a temporary data directory and synthetic sessions. Test both negative paths (disabled capture, non-primary context, malformed config, secret-pattern rejection, inaccessible database) and persistence across process restart. Report mocks and actual host-runtime tests separately.
