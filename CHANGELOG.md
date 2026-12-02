# Changelog

All notable changes will be recorded here. The project remains in pre-release alpha; `v0.1.0a1` is the initial GitHub release. No package-registry release is available.

## 0.1.0a1 — initial alpha (2026-12-02)

- Added local SQLite/FTS memory core, CLI, continuity records, review-gated Markdown knowledge, backup/restore, import/export, and local stdio MCP tools.
- Added optional Hermes provider and a self-contained user-directory plugin builder; tested in one isolated Hermes development runtime.
- Added configuration, security/privacy, backup, integration, and operational documentation.
- Added a documented OpenClaw MCP stdio configuration path; OpenClaw runtime compatibility has not been tested.
- Made solution-event history stable when timestamps tie at second-level precision.
- Added the owner-selected MIT license and third-party dependency boundary documentation. The GitHub release is a pre-release with source archives only; no wheel or package-registry artifact is included.
- Pinned setuptools 84.2.1 in CI's audited environment; dependency auditing remains enabled. Actions run `46869611201` passed the Python 3.11 and 3.14 matrix on the release target commit.
