# Source origin and distribution allowlist (pre-release alpha)

The owner confirmed that the current ContinuVault implementation and included project artwork are authorized for upload, and that no source from employer, client, or legacy proprietary systems is included. This is the owner's representation, not a legal conclusion or independent audit of every contribution or asset.

## Allowlisted repository content

Only the following project materials are candidates for version control and GitHub upload after review:

- `src/continuvault/` — ContinuVault Core and optional adapters.
- `tests/` — synthetic fixtures and unit/integration tests.
- `scripts/` — the self-contained Hermes plugin builder.
- `docs/`, `examples/`, and `configs/` — operating documentation, examples, and placeholder configuration.
- `docs/images/` — versioned project banner (SVG/JPEG) and reviewed article diagrams (SVG/PNG).
- `assets/` — project logo, repository banner, and architecture diagram.
- `.github/` — read-only CI workflow and issue/PR templates.
- Root project metadata and policies: `.gitignore`, `.env.example`, `pyproject.toml`, `README.md`, `LICENSE`, `SOURCE_ALLOWLIST.md`, `CHANGELOG.md`, `COPYRIGHT.md`, `NOTICE.md`, `LICENSE_GUIDE.md`, `TRADEMARK_POLICY.md`, `THIRD_PARTY_LICENSES.md`, `DISCLAIMER.md`, `PRIVACY.md`, `SECURITY.md`, `CONTRIBUTING.md`, and `CODE_OF_CONDUCT.md`.

`LICENSING_OPTIONS.md` is owner-only and excluded by `.gitignore`. It must not be staged or uploaded unless the owner explicitly changes that instruction.

## Excluded material

Do not stage or upload virtual environments, caches, build outputs, editable-install metadata, databases, SQLite sidecars, backups, exports, `.env` files, credentials, personal information, production or historical records, local test reports, scratch files, or deployment secrets. Generated Hermes plugin bundles are built on demand and are not part of the source upload.

## Review boundary

Before upload, inspect the exact staged path list, scan the complete staged tree and generated package, confirm there are no local data files or credentials, and check the existing commit history and author metadata. The owner selected MIT and confirmed upload authority for the included project materials. The user authorized publication to the existing public repository and, separately, the initial GitHub pre-release `v0.1.0a1` after CI, license, and release-security checks. This does not authorize a stable release or package-registry publication.
