# Third-party software inventory

## Scope

The source tree does not vendor third-party library source, binaries, or license texts. ContinuVault's core declares no third-party runtime dependencies. The optional MCP adapter installs `mcp==2.3.0`; PyPI package metadata declares MIT for that package. The package is installed separately by pip and is not copied into ContinuVault's source or wheel. Its dependencies remain separately licensed by their upstream authors.

The build backend and development tools are also installed separately and are not bundled: `setuptools==84.2.1` (build), `pytest==9.2.0` (tests), `ruff==0.17.6` (lint/format), `pip-audit==2.10.1` (dependency audit), and `detect-secrets==1.5.0` (secret scanning). The development environment resolved transitive packages under their own licenses; those dependencies are not part of this repository's source distribution.

| Direct package | Use | Version | License / handling |
|---|---|---:|---|
| Python standard library | Core runtime | Python `>=3.11` | Supplied by the Python runtime; not bundled by ContinuVault. |
| `mcp` | Optional stdio MCP integration | `2.3.0` | MIT declared in package metadata; installed separately, not vendored. |
| `setuptools` | Build backend | `84.2.1` | Build-only; installed separately, not vendored. |
| `pytest` | Tests | `9.2.0` | Development-only; installed separately, not vendored. |
| `ruff` | Lint and format | `0.17.6` | Development-only; installed separately, not vendored. |
| `pip-audit` | Dependency audit | `2.10.1` | Development-only; installed separately, not vendored. |
| `detect-secrets` | Local secret scanning | `1.5.0` | Development-only; installed separately, not vendored. |

`pyproject.toml` pins the direct packages above. Transitive dependencies may vary by Python version, platform markers, or installer resolution; the repository does not contain a complete lock file. A CycloneDX file from the development environment is not a lockfile and does not define a release bill of materials.

## Distribution boundary

An upload using this allowlist contains ContinuVault files only; it does not include the virtual environment, generated wheel, build outputs, package caches, or a dependency bundle. Each dependency's own license and notices govern that separately installed package. Any future release artifact that vendors, bundles, or redistributes dependencies must generate and review an SBOM for that exact artifact and include all required upstream notices.

**Status:** direct dependency declarations and the non-vendored source boundary were reviewed for the public source and source-only GitHub alpha. This is not a complete transitive-license audit or legal clearance; no package artifact bundling dependencies was released.
