# Master-instruction traceability

This is the local implementation/evidence map for the ContinuVault master instruction. It distinguishes implemented local behavior from documentation, external setup, unverified compatibility, and owner/legal gates. It is not a release certification. Evidence below is from the local repository and checks run in the isolated development workspace; no production memory data was used.

## Project scope and controls

| Requirement area | Implementation / evidence | Status |
|---|---|---|
| Project identity, structure, visual assets | `README.md`, `pyproject.toml`, `assets/logo.svg`, `assets/repository-banner.svg`, `docs/architecture.svg`; fresh Git history begins at a new repository root and does not import prior history. | Implemented locally. Name search was preliminary; no trademark/legal clearance. |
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
| Local quality gates | `.venv/bin/ruff format --check src tests scripts`, `.venv/bin/ruff check src tests scripts`, `.venv/bin/python -m pytest -q`. | Latest run: 51 tests passed; Ruff format and lint passed. |
| Package and secret checks | Built `continuvault-0.1.0a1` wheel; installed it into a fresh venv; `init`/`status` passed; inspected archive paths and ran local `detect-secrets`. | Local checks passed. This is not a full security audit or license-compliance finding. |
| Dependency security review | `.venv/bin/pip-audit` was rerun locally. | It reported no known vulnerabilities in the audited environment dependencies and explicitly skipped the local `continuvault` distribution because it was not found on PyPI; this is not a project audit or a license-compliance finding. |
| GitHub Actions | `.github/workflows/ci.yml` defines tests, lint, dependency/secret checks, wheel build and install smoke; YAML parsed locally; permissions are read-only for repository contents. | Workflow has not run on GitHub; actionlint was unavailable. No CI success is claimed. |

## Licensing, repository, and release gates

| Requirement area | Implementation / evidence | Status |
|---|---|---|
| License and ownership documents | Root `LICENSE` (MIT), `COPYRIGHT.md`, `NOTICE.md`, `LICENSE_GUIDE.md`, `TRADEMARK_POLICY.md`, `THIRD_PARTY_LICENSES.md`, `CONTRIBUTING.md`, `PRIVACY.md`, `SECURITY.md`, and `DISCLAIMER.md`. | Owner selected MIT and confirmed upload authorization for included materials. Metadata and documentation are aligned; this remains the owner's representation, not an independent legal opinion. |
| Third-party inventory | `THIRD_PARTY_LICENSES.md` and `pyproject.toml`; core has no third-party runtime dependency, optional `mcp==2.3.0` is separately installed and declares MIT, development/build tools are not bundled. | Direct declarations and non-vendored boundary are documented. No full lockfile or release SBOM exists; no binary or package distribution is part of this upload. |
| Owner-only licensing comparison | `LICENSING_OPTIONS.md` is local-only and gitignored; it remains excluded from Git/upload. | Owner selected MIT; comparison is historical owner-review material and is not uploaded. |
| GitHub repository | GitHub MCP search returned `private:false`, owner/name verified, default branch `main`; latest root read contains only a 16-byte placeholder `README.md`. | Repository is public; project source/docs and CI workflow are not uploaded. User explicitly authorized upload to this existing public repository; no visibility change is planned. |
| Source upload | Exact allowlisted tree, local Git history, secret scan, and prohibited-path checks are required before write. | The 66-file allowlist scan found zero credential candidates. Upload is authorized but blocked pending a filesystem-aware Git write path on the host; no package or tagged release is authorized. |
| Version/release | Package metadata is pre-release `0.1.0a1`; no public package, tag, or GitHub release exists. | No package or tagged release exists. Any public release remains separately gated on release-specific dependency/security checks and explicit owner approval. |
| Topics and advanced GitHub settings | No available GitHub MCP operation was verified for topics or branch/security settings during this work. | Not configured; no alternate credential path was used. |

## Acceptance decision

ContinuVault has a functioning local core, CLI, MCP stdio server, and a synthetic Hermes adapter demonstration. The owner selected MIT and confirmed authorization for the included project materials. The user explicitly authorized upload to the existing public repository after being told it was public. The local test suite and lint pass, and the exact allowlisted tree had no detected credential candidates. The remote repository currently contains only a 16-byte placeholder README; project files and CI are not uploaded. GitHub Actions has not run on an upload commit, and several platform/integration claims remain unverified. No tagged release or package-registry publication has been made.
