# Master-instruction traceability

This document records implementation and evidence for the ContinuVault project brief. It distinguishes implemented behavior from documentation, external setup, unverified compatibility, and owner/legal gates. It is not a release certification. Evidence below is from the project repository and checks run in the isolated development workspace; no production memory data was used.

## Project scope and controls

| Requirement area | Implementation / evidence | Status |
|---|---|---|
| Project identity, structure, visual assets | `README.md`, `pyproject.toml`, `assets/logo.svg`, `assets/repository-banner.svg`, `docs/architecture.svg`, and versioned banner/diagram assets under `docs/images/`; project files were added to the existing public repository without replacing its history. | Published on `main`. Name search remains preliminary; no trademark/legal clearance. |
| Persistent operational memory and retrieval | SQLite/FTS5 store, schema migrations, provenance/trust fields, corrections/supersession, relationships, project/task/checkpoint history, error/solution records. `tests/test_store.py`, `tests/test_continuity.py`. | Implemented and locally tested. |
| Fresh independent installation | Package initializes an empty database; fresh virtual-environment wheel install and `init`/`status` smoke passed. `tests/test_cli.py`, `tests/test_hermes_packaging.py`. | Verified on the current Linux/Python 3.14 development environment only. |
| Privacy, safe paths, and permissions | Local storage; secret-pattern checks are explicitly heuristic; new POSIX database/config paths use restrictive modes; destructive CLI actions require confirmation. `tests/test_security.py`, `tests/test_hermes_provider.py`; `docs/security-privacy.md`. | Implemented; POSIX behavior tested. Existing parent directories and non-POSIX permissions still require user verification. Not a DLP guarantee. |
| Synthetic-only project data and source isolation | `examples/synthetic-workflow.md`, `SOURCE_ALLOWLIST.md`; committed tree and wheel were scanned for secret candidates and prohibited local/legacy references. | No findings in the scans run. Scanners are not proof of absence; no production database or backup is part of the committed tree. |
| Production-system preservation | ContinuVault is isolated to the project/repository; no existing production memory system or unrelated integration was changed during this verification phase. | No production integration was tested. This document does not certify unrelated historical system state. |

## Core functionality and integrations

| Requirement area | Implementation / evidence | Status |
|---|---|---|
| Continuity, project/task/checkpoint tracking, and corrections | Store models and APIs in `src/continuvault/storage.py`; CLI and MCP operations; `tests/test_continuity.py`, `tests/test_cli.py`, `tests/test_mcp_server.py`. | Implemented and locally tested. |
| Duplicate detection, consistency checks, historical maintenance | Non-destructive maintenance command and health/integrity checks; `tests/test_store.py`, `tests/test_cli.py`; `docs/memory-management.md`. | Available as an explicit one-shot operation. No in-process timer or background maintenance daemon; users may schedule the CLI externally. |
| Backup, restore, export/import, retention | WAL-safe backup/restore and portability APIs; `docs/backup-recovery.md`; `tests/test_backup.py`, `tests/test_data_portability.py`. Destinations and retention are user-configurable. | Manual operations verified. Scheduled backups are supported through the host scheduler and documented examples; no built-in scheduler service. Same-device backup limitations are documented. |
| Hermes native provider | Provider adapter, explicit-by-default capture policy, settings-preserving configuration, user-directory plugin builder; `tests/test_hermes_provider.py`, `tests/test_hermes_packaging.py`; synthetic lifecycle smoke passed in one Hermes development environment. | Locally demonstrated in one environment; exact Hermes version was not retained and compatibility across supported versions is not established. Safe activation is opt-in. |
| OpenClaw | `docs/openclaw-integration.md` describes manual MCP stdio use and limits; `docs/support-matrix.md`. | Documentation only. OpenClaw CLI/runtime was unavailable; no native provider, automatic capture, or runtime compatibility is claimed. |
| MCP server | Optional `continuvault-mcp` stdio server, explicit tool surface, destructive-operation checks; `tests/test_mcp_server.py`, `tests/test_mcp_stdio.py`. | Implemented and locally tested with the SDK; no network listener is configured. |
| CLI and Python interface | `continuvault` CLI, package API, documented references; fresh wheel install smoke invoked `init` and `status`. | Implemented and locally exercised. |
| Other agent frameworks | Core can be used via Python, CLI, or manual MCP operations. | No additional platform-specific adapter or automatic capture is verified. MCP support alone is not automatic memory capture. |

## Installation, documentation, QA, and CI

| Requirement area | Implementation / evidence | Status |
|---|---|---|
| Install, configure, upgrade, uninstall guidance | `docs/installation.md`, `docs/configuration.md`, integration guides; install guidance preserves data and warns against replacing providers. | Linux source install and fresh wheel install exercised. Turnkey Hermes activation/uninstall is not established. Docker, Windows, and macOS are unverified. |
| Technical documentation | README, architecture, lifecycle/schema, configuration, API/CLI/MCP, security/privacy, troubleshooting, backup, integration, support matrix, FAQ, synthetic workflow. | Present; compatibility and licensing statements remain qualified. |
| Local quality gates | `.venv/bin/ruff format --check src tests scripts`, `.venv/bin/ruff check src tests scripts`, `.venv/bin/python -m pytest -q`. | Local run: 51 tests passed; Ruff format and lint passed. Latest GitHub Actions run `46886521953` passed Python 3.11 and 3.14 on current `main` head `c295d375d434fb584ddf40fb1cd47a1f8fae5019`. |
| Package and secret checks | Built `continuvault-0.1.0a1` wheel; installed it into a fresh venv; `init`/`status` passed; inspected archive paths and ran local `detect-secrets`. CI also scanned source and wheel contents. | Checks passed. Scanners can miss findings; this is not a full security audit or a license-compliance finding. |
| Dependency security review | `.venv/bin/pip-audit` and the GitHub Actions audit step. CI installs `setuptools==84.2.1` in the audited environment; `pip-audit` remains enabled. | Latest verified run `46886521953` passed on both Python 3.11 and 3.14 at current `main` head `c295d375d434fb584ddf40fb1cd47a1f8fae5019`. `pip-audit` does not assess project source code; the local unpublished distribution was not available from PyPI. |
| GitHub Actions | `.github/workflows/ci.yml` defines tests, lint, dependency/secret checks, wheel build and install smoke; contents permission is read-only. | Latest verified run `46886521953` completed successfully on current `main` at `c295d375d434fb584ddf40fb1cd47a1f8fae5019`; Python 3.11 and 3.14 jobs passed. |

## Licensing, repository, and release gates

| Requirement area | Implementation / evidence | Status |
|---|---|---|
| License and ownership documents | Root `LICENSE` (MIT), `COPYRIGHT.md`, `NOTICE.md`, `LICENSE_GUIDE.md`, `TRADEMARK_POLICY.md`, `THIRD_PARTY_LICENSES.md`, `CONTRIBUTING.md`, `PRIVACY.md`, `SECURITY.md`, and `DISCLAIMER.md`. | Owner selected MIT and confirmed upload authorization for included materials. Metadata and documentation are aligned; this remains the owner's representation, not an independent legal opinion. |
| Third-party inventory | `THIRD_PARTY_LICENSES.md` and `pyproject.toml`; core has no third-party runtime dependency, optional `mcp==2.3.0` is separately installed and declares MIT, development/build tools are not bundled. | Direct declarations and the non-vendored boundary are documented. No full lockfile or release SBOM exists; the GitHub alpha release has source archives only, with no package or release binary attached. |
| Owner-only licensing comparison | `LICENSING_OPTIONS.md` is local-only and gitignored; it remains excluded from Git/upload. | Owner selected MIT; comparison is historical owner-review material and is not uploaded. |
| GitHub repository | Public repository `shahidalparvezmalik/continuvault`, default branch `main`; source, documentation, and CI workflow are present. | Existing repository identity and history were preserved. Repository settings were read back after configuration. |
| Source upload | The reviewed allowlist was published through non-forced child commits; source/wheel secret scans reported no candidates, and included artwork was visually reviewed. | Project source, documentation, workflow, and reviewed artwork are published on `main`. Scans are not proof that no secret exists. |
| Version/release | Package metadata is pre-release `0.1.0a1`; GitHub release `v0.1.0a1` targets `7780a5672b0312675f9a6f281f544f866992130e`. | Public GitHub pre-release verified. No stable release or package-registry publication exists; no package asset was uploaded. |
| Topics and advanced GitHub settings | Repository metadata was read back through the authenticated API. | Homepage is `https://shahidalparvezmalik.com/`; 18 tailored topics are set; Issues, Projects, and Wiki are enabled, while Discussions and Downloads are disabled. |

## Acceptance decision

ContinuVault is a public MIT-licensed pre-release alpha. The release tag `v0.1.0a1` targets `7780a5672b0312675f9a6f281f544f866992130e`, where Actions run `46869611201` passed the Python 3.11 and 3.14 matrix. Maintenance commit `0a5cb60785cbd912d46f5bd277d4e57ec09053a1` corrected generated Hermes README lint; Actions run `46886030697` passed both matrix jobs on that commit. The latest verified `main` head is `c295d375d434fb584ddf40fb1cd47a1f8fae5019`; Actions run `46886521953` passed both Python jobs on that head. Existing repository history was preserved. The owner authorized the included project materials; secret scans reported no candidates, but scans are not proof of absence and the project has not received an independent security audit or complete transitive-license audit. No stable release or package-registry distribution exists. Windows, macOS, Docker, OpenClaw runtime, and production deployment remain unverified.
