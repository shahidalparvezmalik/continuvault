# Support and verification matrix

This matrix separates declared package compatibility from environments actually exercised. It is not a promise of support.

| Component / environment | Declared or observed scope | Verification status |
|---|---|---|
| Python | Package metadata requires Python `>=3.11`; GitHub Actions matrix targets Python 3.11 and 3.14 | Actions run `46869611201` passed both matrix jobs on the release candidate commit, including formatting, lint, tests, dependency audit, source/wheel secret scans, wheel build/install, and CLI smoke. The CI badge shows current branch status. Other versions remain unverified. |
| Linux | Development host and GitHub Actions `ubuntu-latest` runner | Local development uses Python 3.14; Actions run `46869611201` passed Python 3.11 and 3.14 and the fresh wheel/CLI smoke test on Ubuntu. |
| Hermes Agent | One installed Hermes development environment | Provider lifecycle and user-directory discovery/schema smoke test passed with synthetic data; exact Hermes version is not stated here. No support range is claimed. |
| OpenClaw | Current official docs describe third-party MCP stdio integration | Configuration example documented; no OpenClaw runtime test or version verification. Manual MCP calls only; no automatic capture. |
| Other MCP hosts | Standard stdio MCP server | Python MCP client subprocess exercised; every host's config, permissions, and sandbox remain unverified. |
| Windows / macOS | Not tested | Unsupported/unverified. |
| Docker | No image or compose deployment has been verified | Not currently supported. |
| PyPI / public packages | GitHub alpha release `v0.1.0a1` published | GitHub source archives are available; no wheel or package-registry release has been published, so registry installation remains unverified. |

Before advertising a platform, record the exact OS/runtime versions and repeat a clean install, functional, recovery, and integration test using synthetic data. The package's `requires-python` metadata is a compatibility declaration, not proof that every version works.
