# Hermes Agent integration

## Supported integration model

ContinuVault ships a self-contained user-directory memory provider for Hermes. Hermes documents `$HERMES_HOME/plugins/<name>/` as a per-profile location for user-installed memory providers; the provider is activated by name rather than importing every discovered candidate.[7] Hermes also documents that entry-point discovery does not install a package into the selected environment; this project therefore provides a source-built directory provider instead of asking you to pip-install into Hermes's managed environment.[7]

Hermes allows only one external memory provider to be active at a time, alongside its built-in `MEMORY.md` / `USER.md` memory.[8] Selecting ContinuVault changes the active external provider for that profile. Review that change before activation.

## Build the directory provider

The build script copies the ContinuVault package source and static plugin metadata into a new output directory. It refuses to overwrite an existing output and does not modify any Hermes profile or copy databases, backups, `.env` files, or user memory.

From a source checkout:

```bash
python scripts/build_hermes_plugin.py --output /private/build/continuvault-hermes
```

The generated directory contains:

- `__init__.py` — registration wrapper for Hermes's directory-provider loader.
- `plugin.yaml` — provider name/version/description.
- `config_schema.py` — static, reviewed capture-policy choices.
- `vendor/continuvault/` — self-contained core and Hermes adapter source.
- `README.md` — test-profile install and removal steps.

The adapter's configuration uses Hermes's documented provider config schema pattern.[7] It is stored at `$HERMES_HOME/continuvault/config.json`; the profile database is `$HERMES_HOME/continuvault/continuvault.sqlite3`.

## Install in an isolated test profile

Do **not** install this alpha into a production Hermes home as part of this project task. Test it in a new, disposable profile first:

```bash
export HERMES_HOME="$HOME/.hermes-continuvault-test"
mkdir -p "$HERMES_HOME/plugins"
python scripts/build_hermes_plugin.py --output /private/build/continuvault-hermes
cp -a /private/build/continuvault-hermes "$HERMES_HOME/plugins/continuvault"
hermes memory setup
hermes memory status
```

Confirm that `HERMES_HOME` points to the test profile, review the provider choice and select `continuvault` in the setup flow. Then test with synthetic content only, e.g. `Remember: synthetic test content stays in this profile.` Verify the resulting database and recall locally. Avoid real client, personal, or production data during the alpha test.

The default policy is `explicit`: it stores user turns beginning with `Remember:` (optionally prefixed by `Please`). `all_primary_turns` is an explicit opt-in. It stores eligible primary-context user turns as `untrusted`, and should only be enabled after a privacy and retention review. Credential-pattern filtering is heuristic, not comprehensive.

## Disable and uninstall

1. Set `HERMES_HOME` to the exact profile and run `hermes memory off` to disable the external provider.[8]
2. Confirm `hermes memory status` shows no active external provider for that profile.
3. Verify the exact plugin directory is `$HERMES_HOME/plugins/continuvault/` and belongs to this install before removing only that code directory.
4. Preserve `$HERMES_HOME/continuvault/` (the database and config), backups, and exports unless the owner separately authorizes their deletion.

The integration does not implement a production installer or automatic data-removal path. Deleting plugin code does not imply permission to delete its data.

## Verification completed

- The builder generated a directory-provider package without adding a database or `.env` file.
- The provider was discovered through Hermes's real user-directory loader in a temporary `HERMES_HOME`.
- Hermes loaded the static capture-policy schema.
- The actual Hermes `MemoryManager` lifecycle captured synthetic explicit memory and persisted it to the temporary profile's SQLite database.
- The test profile was deleted with the temporary test directory; no production Hermes profile was changed by this test.

This verifies one development Hermes runtime, not every Hermes release, installation layout, plugin-isolation mode, operating system, or production configuration. No production provider was activated.

## Other agents

The separate MCP server supports manual stdio tool calls; it does not automatically capture conversations. OpenClaw's documented MCP stdio path is described in [OpenClaw integration](openclaw-integration.md), but no OpenClaw runtime test was performed and no native OpenClaw memory provider is included. See [MCP integration](mcp-integration.md).

## Sources

[7] https://hermes-agent.nousresearch.com/docs/developer-guide/memory-provider-plugin — Hermes Agent developer guide: memory-provider plugins
[8] https://hermes-agent.nousresearch.com/docs/user-guide/features/memory-providers — Hermes Agent user guide: memory providers
