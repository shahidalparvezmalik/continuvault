# Support and verification matrix

This matrix separates declared package compatibility from environments actually exercised. It is not a promise of support.

| Component / environment | Declared or observed scope | Verification status |
|---|---|---|
| Python | Package metadata requires Python `>=3.11` | Development/test environment used Python 3.14; other versions are not independently verified in this matrix. |
| Linux | Current development host | Core and CLI tests have been run in the development environment; a clean release installation needs a fresh-environment check. |
| Hermes Agent | One installed Hermes development environment | Provider lifecycle and user-directory discovery/schema smoke test passed with synthetic data; exact Hermes version is not stated here. No support range is claimed. |
| OpenClaw | Current official docs describe third-party MCP stdio integration | Configuration example documented; no OpenClaw runtime test or version verification. Manual MCP calls only; no automatic capture. |
| Other MCP hosts | Standard stdio MCP server | Python MCP client subprocess exercised; every host's config, permissions, and sandbox remain unverified. |
| Windows / macOS | Not tested | Unsupported/unverified. |
| Docker | No image or compose deployment has been verified | Not currently supported. |
| PyPI / public packages | Not published | No registry installation verification; publication is not authorized. |

Before advertising a platform, record the exact OS/runtime versions and repeat a clean install, functional, recovery, and integration test using synthetic data. The package's `requires-python` metadata is a compatibility declaration, not proof that every version works.
