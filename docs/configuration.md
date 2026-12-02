# Configuration

## Data location

`continuvault` uses one local SQLite file and a sibling Markdown knowledge directory.

Precedence for the database path:

1. `--database PATH` on CLI commands (place it before the subcommand).
2. `CONTINUVAULT_HOME`, interpreted as a **directory** containing `continuvault.sqlite3`.
3. Platform default:
   - Linux: `$XDG_DATA_HOME/continuvault/continuvault.sqlite3`, or `~/.local/share/continuvault/continuvault.sqlite3`.
   - macOS: `~/Library/Application Support/ContinuVault/continuvault.sqlite3` (not yet verified on macOS).
   - Windows: `%LOCALAPPDATA%\ContinuVault\continuvault.sqlite3` (not yet verified on Windows).

The CLI's reviewed Markdown store is placed at `<database-parent>/knowledge/`. `--database` can therefore select both the database and knowledge-root parent. Use a dedicated private directory rather than a shared or synchronized folder unless you understand its access and backup behavior.

Example:

```bash
export CONTINUVAULT_HOME="$HOME/.local/share/continuvault-work"
continuvault init
continuvault status
```

An explicit file path is also supported:

```bash
continuvault --database "$HOME/private/cv/continuvault.sqlite3" init
```

## Hermes capture policy

The optional Hermes adapter reads `$HERMES_HOME/continuvault/config.json`. Supported `capture_policy` values are:

- `explicit` (default): store only a user message beginning with `Remember:` (optional leading `Please` is accepted).
- `all_primary_turns`: store every eligible user turn from the primary context as `untrusted`; non-primary contexts are skipped.

Example config, created by the provider's config-save hook:

```json
{"capture_policy":"explicit"}
```

Config saves are atomic and preserve other JSON keys in the ContinuVault config file. If an existing file is unreadable or is not a JSON object, the provider refuses to replace it. The config and provider data live under the active Hermes profile; confirm the intended test profile before activation.

The provider filters likely credential-shaped text and uses the active profile's `hermes_home`. The exact installed Hermes setup and activation workflow must be checked for the target version; this alpha does not activate itself or replace another provider.

## Trust and provenance

Memory records carry `source`, `trust`, `category`, timestamps, and JSON metadata. Supported trust labels are `user_confirmed`, `verified`, `unverified`, and `untrusted`. Import defaults to `untrusted`; preserve imported trust only after you have independently validated the source. A trust label is not a cryptographic proof.

## Permissions and private paths

New database, backup, manifest, export, and knowledge files are created with restrictive permissions on POSIX systems; the Markdown knowledge directory is set to owner-only permissions. If an existing data directory is reused, verify that its directory permissions and ownership are appropriate. Windows ACL behavior is not yet verified. Do not place the database, backups, or exports in the Git working tree.

## Scheduler configuration

ContinuVault does not run a background scheduler. Choose the interval in cron, systemd timers, Windows Task Scheduler, or another local scheduler. Schedule `continuvault maintenance` at a user-selected frequency and use timestamped `backup --destination-dir` commands for backups. See [backup and recovery](backup-recovery.md) for examples. There is no project-wide default retention period.
