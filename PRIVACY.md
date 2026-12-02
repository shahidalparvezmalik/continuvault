# Privacy and data handling

ContinuVault is designed for local-first operation. The core package has no mandatory external database, embedding service, cloud memory provider, telemetry endpoint, or network listener. The optional MCP server uses local stdio. Optional agent integrations must be installed and configured separately.

## Stored data

- The standalone CLI stores structured records in a local SQLite database and reviewed knowledge in a sibling `knowledge/` directory.
- The Hermes provider stores its profile-scoped database and capture configuration under `$HERMES_HOME/continuvault/`.
- Backups and exports are created only when the user or agent invokes the relevant operation; protect their destinations as carefully as the live database.
- Memory content may include personal or sensitive information supplied by the user. Avoid storing credentials, regulated data, or confidential records unless you have explicitly assessed the risk and authorization.

## Capture and control

The Hermes provider defaults to explicit `Remember:` capture. Its `all_primary_turns` policy is opt-in and stores eligible text as untrusted. MCP calls are manual and do not automatically capture full conversations. Users can correct, export, selectively delete, or explicitly reset records through documented operations. Reset does not delete backups or separately exported bundles.

## Security limitations

File permissions are restrictive on supported POSIX creation paths, but local administrator/root access can bypass them. Encryption at rest is not implemented by the core. Credential-pattern checks cover memory/metadata, project/task/checkpoint fields, errors and solutions, work history, reviewed knowledge, and imported memory content, but are heuristic and not a DLP guarantee; there is no general personal-data classifier or sensitive-information redactor. Review directory permissions, OS accounts, backups, and retention settings yourself. No hidden telemetry is intentionally implemented; this has not been confirmed by a third-party audit.

This document describes current project behavior, not a legal privacy notice or guarantee. Review the source and configuration for the release you deploy.
