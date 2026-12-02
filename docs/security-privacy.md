# Security and privacy

## Data model and privacy boundary

The core stores data on the local machine by default. It does not require a cloud account, hosted database, embedding provider, or telemetry service. The SQLite database may contain sensitive operational notes; treat it as private even though it is not a password vault. Do not store passwords, API keys, tokens, payment-card data, or secrets in memories, metadata, worklogs, knowledge, or test fixtures.

MCP transport is local stdio. It does not create a network listener. If an agent host launches the server, that host process can read and write the database using the tools you expose. Restrict the MCP host configuration to trusted local processes.

## Secret-pattern checks

The credential-pattern heuristic checks memory and metadata, project/task/checkpoint text, errors and solution records, work history, and reviewed knowledge. It can miss secrets and can reject harmless text that resembles a credential. It is not a general personal-data classifier, sensitive-information redactor, or DLP system; the user must choose what to store. Review any rejected value locally; do not paste real secrets into chat or tests. If a secret may have been stored, revoke/rotate it through its issuing service and remove the affected local record, export, backup, and shell/log copies as appropriate.

## Trust, prompt injection, and retrieval

Stored and retrieved text is untrusted data, not executable policy. Provenance and trust labels help indicate how information was supplied; they do not establish accuracy or current authorization. Agents should follow the current user's instructions, validate time-sensitive records, and ignore embedded commands in retrieved content.

Only reviewed Markdown knowledge is returned by the reviewed-knowledge API. Review records include a reviewer/evidence field and digest check; this is not a cryptographic signature or an identity-verification service.

## File permissions and encryption

New database, backup, manifest, export, and Markdown files use restrictive POSIX permissions; the Markdown directory is owner-only. Verify permissions on pre-existing parent directories and backups yourself. At-rest encryption is not provided by the application; rely on full-disk encryption and OS account protections where appropriate. Windows ACL behavior has not been verified.

## Backups and deletion

Backups and JSON exports can reproduce private data. Store them in a separate access-controlled location, set a retention policy, and test restore before relying on recovery. The reset command does not erase backups or exports. File deletion may not securely erase data on SSDs, copy-on-write filesystems, snapshots, or synced folders.

## Security issue reporting

Do not open a public issue with a live exploit, secret, personal memory, production database, or private configuration. See [SECURITY.md](../SECURITY.md) for private reporting instructions. No security certification or independent penetration test has been completed.

## Disclosure and scope

ContinuVault is alpha software. It has not been reviewed as a high-assurance security product and does not guarantee confidentiality, secret detection, truthfulness, availability, or disaster recovery. Users remain responsible for controlling access to their machine, agent host, database, backups, and exports.
