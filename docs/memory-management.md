# Memory and continuity management

## Records

A memory record contains text, category, source/provenance, trust, status, timestamps, optional JSON metadata, and an identifier. Search is lexical FTS5 over active records by default. Corrections create a new record and mark the prior record superseded; they do not silently erase history. Directional links can relate records without merging them.

Trust labels:

- `user_confirmed` — explicitly supplied or confirmed by the user.
- `verified` — independently checked with supporting evidence.
- `unverified` — recorded but not independently validated.
- `untrusted` — imported or automatically captured content that should be treated cautiously.

Trust labels are descriptive and are not a guarantee of truth.

## CLI

```bash
# Add a synthetic example only; do not place secrets here.
continuvault memory add "Synthetic note: the recovery guide is in project docs." \
  --category project --source user --trust user_confirmed

continuvault memory search "recovery guide"
continuvault memory correct <memory-id> "Synthetic corrected note." --source user
continuvault memory changes <memory-id>
continuvault memory delete <memory-id> --confirm <memory-id>
```

Deletion confirmation must exactly repeat the ID. The reset command requires the exact phrase `RESET ALL MEMORY` and erases live database records and the adjacent reviewed-knowledge directory; it does not erase backups or exports. Read [backup and recovery](backup-recovery.md) first.

## Projects, tasks, checkpoints, and work history

Projects and tasks represent ongoing work. Checkpoints preserve a named state and supporting evidence; a checkpoint cannot be labeled verified without evidence. Work-history events are date-filterable and can be linked to a project/task. They support continuity across sessions without claiming that incomplete work is complete.

Error and solution records retain separate states. A solution may be attempted or failed; verified status requires evidence. Record what was tried and what the observed result was rather than upgrading a hypothesis to a verified fix.

## Reviewed knowledge

The Markdown knowledge store separates drafts from reviewed articles:

1. Create a draft.
2. Inspect its content and source.
3. Approve it with a reviewer and evidence.
4. Retrieve through the reviewed-only API/CLI.

Edits after approval change the recorded digest and retrieval refuses the modified content until it is reviewed again. Review is a workflow control, not a signature or proof of factual accuracy.

## Automatic capture

- Standalone Python and CLI calls store only what the caller explicitly submits.
- Hermes provider default is `explicit`: the user message must start with `Remember:` (optionally preceded by `Please`).
- `all_primary_turns` is an optional Hermes capture policy and stores eligible primary user turns with `untrusted` trust. It is not the default; consider privacy and retention before enabling it.
- MCP tools are manual calls. The MCP server does not ingest full conversations by itself.

## Export and import

The JSON portability bundle preserves selected memories, their relationships, and change receipts. By default imported trust is downgraded to `untrusted`; preserving external trust requires an explicit API/CLI option and independent validation. Export bundles do not contain every operational table or reviewed Markdown article; use a full verified SQLite backup for whole-database recovery.

## Data quality practice

- Separate stable preferences, time-sensitive tasks, facts, decisions, and hypotheses.
- Include source, date, scope, and evidence when relevant.
- Correct outdated records instead of adding an unlinked contradiction.
- Keep personal, client, and production details out of synthetic tests and public issues.
- Revalidate current deadlines and status before taking action based on older records.
