"""Command-line interface for a standalone ContinuVault installation."""

from __future__ import annotations

import argparse
import json
import os
import sqlite3
import sys
from collections.abc import Sequence
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from continuvault.knowledge import ReviewedKnowledgeStore
from continuvault.storage import MemoryStore


def default_database_path() -> Path:
    """Return a per-user data path without reading agent or production configuration."""
    override = os.environ.get("CONTINUVAULT_HOME")
    if override:
        data_dir = Path(override).expanduser()
    elif os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
        if base:
            data_dir = Path(base).expanduser() / "ContinuVault"
        else:
            data_dir = Path.home() / "ContinuVault"
    elif sys.platform == "darwin":
        data_dir = Path.home() / "Library" / "Application Support" / "ContinuVault"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
        data_dir = base.expanduser() / "continuvault"
    return data_dir / "continuvault.sqlite3"


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="continuvault",
        description="Local-first persistent memory for AI agents.",
    )
    parser.add_argument(
        "--database",
        type=Path,
        default=None,
        help="database path (default: per-user ContinuVault data directory)",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init", help="initialize an empty local database")
    commands.add_parser("status", help="show database health and memory counts")

    memory = commands.add_parser("memory", help="create or search memory records")
    memory_commands = memory.add_subparsers(dest="memory_command", required=True)
    add = memory_commands.add_parser("add", help="add one memory record")
    add.add_argument("content")
    add.add_argument("--category", default="general")
    add.add_argument("--source", default="user")
    add.add_argument(
        "--trust",
        choices=("user_confirmed", "verified", "unverified", "untrusted"),
        default="unverified",
    )
    search = memory_commands.add_parser("search", help="search active memory records")
    search.add_argument("query")
    search.add_argument("--limit", type=int, default=10)

    correct = memory_commands.add_parser("correct", help="supersede a memory with corrected text")
    correct.add_argument("memory_id")
    correct.add_argument("content")
    correct.add_argument("--category")
    correct.add_argument("--source", default="user")
    correct.add_argument(
        "--trust",
        choices=("user_confirmed", "verified", "unverified", "untrusted"),
        default="user_confirmed",
    )

    delete = memory_commands.add_parser(
        "delete", help="delete one memory after explicit confirmation"
    )
    delete.add_argument("memory_id")
    delete.add_argument("--confirm-memory-id", required=True)

    changes = memory_commands.add_parser("changes", help="show memory change receipts")
    changes.add_argument("memory_id", nargs="?")

    export = memory_commands.add_parser("export", help="export memories to a private JSON bundle")
    export.add_argument("destination", type=Path)
    export.add_argument("--include-history", action="store_true")

    import_command = memory_commands.add_parser(
        "import", help="import a JSON bundle as untrusted by default"
    )
    import_command.add_argument("source", type=Path)
    import_command.add_argument("--preserve-trust", action="store_true")

    backup = commands.add_parser("backup", help="create and verify a SQLite backup")
    backup_destinations = backup.add_mutually_exclusive_group(required=True)
    backup_destinations.add_argument("--destination", type=Path, help="explicit backup file path")
    backup_destinations.add_argument(
        "--destination-dir", type=Path, help="directory for a timestamped backup file"
    )
    backup.add_argument(
        "--retention-days",
        type=int,
        help="prune only expired verified continuvault-backup-*.sqlite3 files in this directory",
    )

    restore = commands.add_parser("restore", help="restore a verified SQLite backup")
    restore.add_argument("--source", type=Path, required=True)
    restore.add_argument("--overwrite", action="store_true", help="replace an existing database")

    commands.add_parser("maintenance", help="run non-destructive integrity and duplicate checks")
    reset = commands.add_parser("reset", help="erase all stored data after explicit confirmation")
    reset.add_argument("--confirm", choices=("RESET ALL MEMORY",), required=True)

    worklog = commands.add_parser("worklog", help="record or query a daily work history")
    worklog_commands = worklog.add_subparsers(dest="worklog_command", required=True)
    worklog_add = worklog_commands.add_parser("add", help="append a work-history event")
    worklog_add.add_argument("event_type")
    worklog_add.add_argument("summary")
    worklog_add.add_argument("--details", default="")
    worklog_add.add_argument("--project-id")
    worklog_add.add_argument("--task-id")
    worklog_add.add_argument("--date")
    worklog_add.add_argument("--source", default="user")
    worklog_add.add_argument(
        "--trust",
        choices=("user_confirmed", "verified", "unverified", "untrusted"),
        default="user_confirmed",
    )
    worklog_list = worklog_commands.add_parser("list", help="list work-history events")
    worklog_list.add_argument("--start-date")
    worklog_list.add_argument("--end-date")
    worklog_list.add_argument("--project-id")
    worklog_list.add_argument("--limit", type=int, default=100)

    knowledge = commands.add_parser("knowledge", help="manage reviewed Markdown knowledge")
    knowledge_commands = knowledge.add_subparsers(dest="knowledge_command", required=True)
    knowledge_add = knowledge_commands.add_parser("add", help="create a knowledge draft")
    knowledge_add.add_argument("slug")
    knowledge_add.add_argument("title")
    knowledge_add.add_argument("content")
    knowledge_add.add_argument("--source", required=True)
    knowledge_review = knowledge_commands.add_parser("review", help="approve a knowledge draft")
    knowledge_review.add_argument("slug")
    knowledge_review.add_argument("--reviewer", required=True)
    knowledge_review.add_argument("--evidence", required=True)
    knowledge_review.add_argument("--tag", action="append", default=[])
    knowledge_commands.add_parser("list", help="list reviewed knowledge metadata")
    knowledge_get = knowledge_commands.add_parser("get", help="retrieve reviewed knowledge")
    knowledge_get.add_argument("slug")
    mcp = commands.add_parser("mcp", help="run the optional local MCP server")
    mcp_commands = mcp.add_subparsers(dest="mcp_command", required=True)
    mcp_commands.add_parser("serve", help="serve MCP tools over stdio")

    return parser


def _json_default(value: Any) -> Any:
    if isinstance(value, Path):
        return str(value)
    raise TypeError(f"Value of type {type(value).__name__} is not JSON serializable.")


def _emit(value: Any, *, stream: Any = None) -> None:
    print(
        json.dumps(value, ensure_ascii=False, sort_keys=True, default=_json_default),
        file=stream or sys.stdout,
    )


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    database = (args.database or default_database_path()).expanduser()
    existed = database.exists()

    if args.command == "mcp":
        from continuvault.mcp_server import run

        return run(database)

    if args.command == "status":
        try:
            report = MemoryStore.inspect_database(database)
        except (OSError, ValueError, sqlite3.Error) as exc:
            _emit({"database": database, "error": str(exc)})
            return 1
        _emit(report)
        return 0 if report.get("integrity_ok") and report.get("fts_ok") else 1

    if args.command == "restore":
        try:
            restored_path = MemoryStore.restore_from(
                args.source, database, overwrite=args.overwrite
            )
        except (OSError, ValueError, sqlite3.Error) as exc:
            _emit({"error": str(exc)}, stream=sys.stderr)
            return 2
        _emit({"restored": True, "database": restored_path})
        return 0

    try:
        with MemoryStore(database) as store:
            if args.command == "init":
                _emit({"initialized": True, "created": not existed, "database": database})
                return 0
            if args.command == "backup":
                destination = args.destination
                if args.destination_dir is not None:
                    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
                    destination = args.destination_dir / f"continuvault-backup-{stamp}.sqlite3"
                if args.retention_days is not None:
                    if not 1 <= args.retention_days <= 3650:
                        raise ValueError("--retention-days must be between 1 and 3650.")
                    if not destination.name.startswith("continuvault-backup-"):
                        raise ValueError(
                            "Retention requires a continuvault-backup-*.sqlite3 filename."
                        )
                backup_report = store.backup_to(destination)
                if args.retention_days is not None:
                    backup_report["retention"] = store.prune_backups(
                        destination.parent,
                        retention_days=args.retention_days,
                    )
                _emit(backup_report)
                return 0
            if args.command == "maintenance":
                report = store.run_maintenance()
                _emit(asdict(report))
                return 0 if report.integrity_ok and report.fts_ok else 1
            if args.command == "reset":
                reset_counts = store.reset_all(confirm=args.confirm == "RESET ALL MEMORY")
                reset_counts["reviewed_knowledge_files"] = ReviewedKnowledgeStore(
                    database.parent / "knowledge"
                ).reset_all(confirm=True)
                _emit(reset_counts)
                return 0
            if args.command == "knowledge":
                knowledge_store = ReviewedKnowledgeStore(database.parent / "knowledge")
                if args.knowledge_command == "add":
                    article = knowledge_store.create(
                        args.slug, args.title, args.content, source=args.source
                    )
                    _emit(asdict(article))
                    return 0
                if args.knowledge_command == "review":
                    article = knowledge_store.approve(
                        args.slug,
                        reviewer=args.reviewer,
                        evidence=args.evidence,
                        tags=args.tag,
                    )
                    _emit(asdict(article))
                    return 0
                if args.knowledge_command == "list":
                    articles = knowledge_store.list_reviewed()
                    summaries = [
                        {key: value for key, value in asdict(article).items() if key != "content"}
                        for article in articles
                    ]
                    _emit(summaries)
                    return 0
                if args.knowledge_command == "get":
                    _emit(asdict(knowledge_store.get_reviewed(args.slug)))
                    return 0
            if args.command == "worklog" and args.worklog_command == "add":
                event = store.record_work_event(
                    args.event_type,
                    args.summary,
                    details=args.details,
                    project_id=args.project_id,
                    task_id=args.task_id,
                    event_date=args.date,
                    source=args.source,
                    trust=args.trust,
                )
                _emit(asdict(event))
                return 0
            if args.command == "worklog" and args.worklog_command == "list":
                events = store.work_history(
                    start_date=args.start_date,
                    end_date=args.end_date,
                    project_id=args.project_id,
                    limit=args.limit,
                )
                _emit([asdict(event) for event in events])
                return 0
            if args.command == "memory" and args.memory_command == "add":
                memory = store.add_memory(
                    args.content,
                    category=args.category,
                    source=args.source,
                    trust=args.trust,
                )
                _emit(asdict(memory))
                return 0
            if args.command == "memory" and args.memory_command == "search":
                memories = store.search(args.query, limit=args.limit)
                _emit([asdict(memory) for memory in memories])
                return 0
            if args.command == "memory" and args.memory_command == "correct":
                memory = store.correct_memory(
                    args.memory_id,
                    args.content,
                    category=args.category,
                    source=args.source,
                    trust=args.trust,
                )
                _emit(asdict(memory))
                return 0
            if args.command == "memory" and args.memory_command == "delete":
                if args.confirm_memory_id != args.memory_id:
                    raise ValueError("--confirm-memory-id must exactly match the target memory ID.")
                store.delete_memory(args.memory_id, confirm=True)
                _emit({"deleted": True, "memory_id": args.memory_id})
                return 0
            if args.command == "memory" and args.memory_command == "changes":
                receipts = store.memory_change_receipts(args.memory_id)
                _emit([asdict(receipt) for receipt in receipts])
                return 0
            if args.command == "memory" and args.memory_command == "export":
                _emit(store.export_memories(args.destination, include_history=args.include_history))
                return 0
            if args.command == "memory" and args.memory_command == "import":
                _emit(store.import_memories(args.source, preserve_trust=args.preserve_trust))
                return 0
    except (ValueError, KeyError, OSError, sqlite3.Error) as exc:
        _emit({"error": str(exc)}, stream=sys.stderr)
        return 2

    _emit({"error": "Unsupported command."}, stream=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
