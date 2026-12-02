# Security policy (pre-release alpha)

ContinuVault is a public pre-release alpha (`v0.1.0a1`) and has not received an independent security audit. Do not use it as a security boundary or with sensitive production data without your own review.

## Reporting a vulnerability

Do not open a public issue containing exploit details, credentials, personal data, or private memory. Contact the repository owner through the already-established private channel and provide a concise report, affected version/commit, reproduction steps using synthetic data, impact, and any mitigation. Do not attach real user databases or secrets. No public security contact address is designated yet.

## Security scope

The core is local-first SQLite with a local stdio MCP transport. It does not implement a remote MCP listener, encryption at rest, multi-tenant isolation, or a built-in authentication system. Local process permissions govern access. The credential-pattern filter is heuristic and must not be relied on to detect every secret. Import/export and backup files require owner-controlled filesystem permissions.

Security support and a supported-version matrix have not yet been established. Report only versions and configurations actually tested; see `docs/support-matrix.md`.

## Private-alpha response

For a suspected exposure, stop distribution, preserve relevant evidence without reproducing credentials, remove the affected material from current artifacts and history, rotate any real exposed credentials, and repeat source/artifact scanning before any authorized upload. Do not send confidential code to external scanners.
