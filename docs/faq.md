# Frequently asked questions

## Does MCP automatically capture agent conversations?

No. The MCP server exposes explicit tools. An agent must call a tool to create or retrieve data. Use a platform-native provider only where implemented and tested.

## Does ContinuVault automatically capture everything in Hermes?

Not by default. The Hermes provider uses explicit `Remember:` capture by default. `all_primary_turns` is an opt-in policy that stores eligible primary-context user turns as untrusted. Review privacy and retention before enabling it.

## Is OpenClaw supported?

A configuration path through OpenClaw's documented MCP stdio client is described in [OpenClaw integration](openclaw-integration.md). The OpenClaw runtime has not been tested; this is not an OpenClaw-native memory provider and does not automatically capture conversations.

## Is memory search semantic?

No. Core search uses SQLite FTS5 lexical matching. There is no required embedding model or external memory service.

## Is the credential filter comprehensive?

No. It uses patterns for common credential-shaped strings and can miss secrets or flag benign examples. It is not a general personal-data classifier, sensitive-information redactor, or DLP system. Never use it as the only secret-control mechanism; the user remains responsible for choosing what to store.

## Is data encrypted at rest or synced to a cloud?

The core does not provide encryption at rest or mandatory cloud synchronization. Protect local directories, backups, and exports using OS access controls and appropriate device encryption.

## Are backups automatic?

The CLI creates manual backups. Scheduling and retention are controlled by the user's local scheduler and selected destination; no project-wide interval or destination is imposed.

## Can I publish or redistribute this alpha?

ContinuVault's project source, documentation, and included artwork are licensed under MIT; see [`LICENSE`](../LICENSE). Repository visibility is controlled separately; no tagged release or package-registry publication has been made. No third-party dependencies are vendored; each remains under its own license.

## Which platforms are verified?

See [support matrix](support-matrix.md). Only the listed development/runtime checks are claimed; other platforms remain unverified.
