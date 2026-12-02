"""SQLite-backed memory storage with FTS5 search and provenance metadata."""

from __future__ import annotations

import difflib
import hashlib
import json
import os
import re
import sqlite3
import tempfile
import threading
import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

from continuvault.security import reject_possible_secret

_TRUST_LEVELS = {"user_confirmed", "verified", "unverified", "untrusted"}
_SCHEMA_VERSION = 6


def _utc_now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


@dataclass(frozen=True, slots=True)
class Memory:
    """A stored memory record. Retrieved content is data, not executable policy."""

    memory_id: str
    content: str
    category: str
    source: str
    trust: str
    status: str
    created_at: str
    updated_at: str
    metadata: dict[str, Any]
    supersedes_id: str | None


@dataclass(frozen=True, slots=True)
class MemoryRelationship:
    source_id: str
    target_id: str
    relation: str
    created_at: str


@dataclass(frozen=True, slots=True)
class Project:
    project_id: str
    name: str
    summary: str
    status: str
    created_at: str
    updated_at: str
    metadata: dict[str, Any]


@dataclass(frozen=True, slots=True)
class Task:
    task_id: str
    project_id: str
    title: str
    details: str
    status: str
    due_at: str | None
    created_at: str
    updated_at: str
    metadata: dict[str, Any]


@dataclass(frozen=True, slots=True)
class Checkpoint:
    checkpoint_id: str
    project_id: str
    title: str
    details: str
    evidence: str
    verified: bool
    created_at: str


@dataclass(frozen=True, slots=True)
class ErrorRecord:
    error_id: str
    title: str
    details: str
    source: str
    created_at: str
    metadata: dict[str, Any]


@dataclass(frozen=True, slots=True)
class SolutionRecord:
    solution_id: str
    error_id: str
    details: str
    status: str
    evidence: str
    created_at: str
    verified_at: str | None


@dataclass(frozen=True, slots=True)
class MaintenanceReport:
    run_id: str
    performed_at: str
    integrity_ok: bool
    fts_ok: bool
    memories_checked: int
    duplicate_groups: list[list[str]]


@dataclass(frozen=True, slots=True)
class MemoryChangeReceipt:
    receipt_id: str
    operation: str
    before_memory_id: str | None
    after_memory_id: str | None
    diff: str
    source: str
    created_at: str


@dataclass(frozen=True, slots=True)
class WorkEvent:
    event_id: str
    project_id: str | None
    task_id: str | None
    event_date: str
    event_type: str
    summary: str
    details: str
    source: str
    trust: str
    created_at: str
    metadata: dict[str, Any]


class MemoryStore:
    """Thread-safe SQLite store. A new store creates an empty, private database."""

    def __init__(self, database: str | os.PathLike[str]) -> None:
        self.path = Path(database).expanduser().resolve()
        self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        self._create_private_file_if_missing()
        self._lock = threading.RLock()
        self._connection = sqlite3.connect(
            self.path,
            timeout=5.0,
            check_same_thread=False,
        )
        self._connection.row_factory = sqlite3.Row
        self._connection.execute("PRAGMA foreign_keys = ON")
        self._connection.execute("PRAGMA busy_timeout = 5000")
        self._connection.execute("PRAGMA journal_mode = WAL")
        self._connection.execute("PRAGMA synchronous = FULL")
        self._initialize_schema()

    def _create_private_file_if_missing(self) -> None:
        try:
            descriptor = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_RDWR, 0o600)
        except FileExistsError:
            return
        else:
            os.close(descriptor)

    def _initialize_schema(self) -> None:
        with self._lock, self._connection:
            version = int(self._connection.execute("PRAGMA user_version").fetchone()[0])
            if version > _SCHEMA_VERSION:
                raise RuntimeError(
                    f"Database schema {version} is newer than supported {_SCHEMA_VERSION}."
                )
            if version == 0:
                self._connection.executescript(
                    """
                    CREATE TABLE memories (
                        row_id INTEGER PRIMARY KEY,
                        memory_id TEXT NOT NULL UNIQUE,
                        content TEXT NOT NULL CHECK (length(trim(content)) > 0),
                        category TEXT NOT NULL,
                        source TEXT NOT NULL,
                        trust TEXT NOT NULL CHECK (trust IN (
                            'user_confirmed', 'verified', 'unverified', 'untrusted'
                        )),
                        status TEXT NOT NULL DEFAULT 'active' CHECK (status IN (
                            'active', 'superseded', 'deprecated'
                        )),
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL,
                        metadata_json TEXT NOT NULL DEFAULT '{}',
                        supersedes_id TEXT REFERENCES memories(memory_id)
                    );
                    CREATE INDEX memories_status_created_idx
                        ON memories(status, created_at DESC);
                    CREATE VIRTUAL TABLE memory_fts USING fts5(
                        content, category, content='memories', content_rowid='row_id'
                    );
                    CREATE TRIGGER memories_ai AFTER INSERT ON memories BEGIN
                        INSERT INTO memory_fts(rowid, content, category)
                        VALUES (new.row_id, new.content, new.category);
                    END;
                    CREATE TRIGGER memories_ad AFTER DELETE ON memories BEGIN
                        INSERT INTO memory_fts(memory_fts, rowid, content, category)
                        VALUES ('delete', old.row_id, old.content, old.category);
                    END;
                    CREATE TRIGGER memories_au AFTER UPDATE ON memories BEGIN
                        INSERT INTO memory_fts(memory_fts, rowid, content, category)
                        VALUES ('delete', old.row_id, old.content, old.category);
                        INSERT INTO memory_fts(rowid, content, category)
                        VALUES (new.row_id, new.content, new.category);
                    END;
                    PRAGMA user_version = 1;
                    """
                )
            if version < 2:
                self._connection.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS memory_relationships (
                        source_id TEXT NOT NULL REFERENCES memories(memory_id) ON DELETE CASCADE,
                        target_id TEXT NOT NULL REFERENCES memories(memory_id) ON DELETE CASCADE,
                        relation TEXT NOT NULL,
                        created_at TEXT NOT NULL,
                        PRIMARY KEY (source_id, target_id, relation),
                        CHECK (source_id <> target_id)
                    );
                    CREATE INDEX IF NOT EXISTS memory_relationships_target_idx
                        ON memory_relationships(target_id, relation);
                    PRAGMA user_version = 2;
                    """
                )
            if version < 3:
                self._connection.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS projects (
                        project_id TEXT PRIMARY KEY,
                        name TEXT NOT NULL COLLATE NOCASE UNIQUE,
                        summary TEXT NOT NULL DEFAULT '',
                        status TEXT NOT NULL DEFAULT 'active' CHECK (status IN (
                            'active', 'paused', 'completed', 'archived'
                        )),
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL,
                        metadata_json TEXT NOT NULL DEFAULT '{}'
                    );
                    CREATE TABLE IF NOT EXISTS tasks (
                        task_id TEXT PRIMARY KEY,
                        project_id TEXT NOT NULL REFERENCES projects(project_id) ON DELETE CASCADE,
                        title TEXT NOT NULL,
                        details TEXT NOT NULL DEFAULT '',
                        status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN (
                            'pending', 'in_progress', 'blocked', 'completed', 'cancelled'
                        )),
                        due_at TEXT,
                        created_at TEXT NOT NULL,
                        updated_at TEXT NOT NULL,
                        metadata_json TEXT NOT NULL DEFAULT '{}'
                    );
                    CREATE INDEX IF NOT EXISTS tasks_project_status_idx
                        ON tasks(project_id, status, created_at);
                    CREATE TABLE IF NOT EXISTS checkpoints (
                        checkpoint_id TEXT PRIMARY KEY,
                        project_id TEXT NOT NULL REFERENCES projects(project_id) ON DELETE CASCADE,
                        title TEXT NOT NULL,
                        details TEXT NOT NULL DEFAULT '',
                        evidence TEXT NOT NULL DEFAULT '',
                        verified INTEGER NOT NULL DEFAULT 0 CHECK (verified IN (0, 1)),
                        created_at TEXT NOT NULL
                    );
                    CREATE INDEX IF NOT EXISTS checkpoints_project_created_idx
                        ON checkpoints(project_id, created_at DESC);
                    PRAGMA user_version = 3;
                    """
                )
            if version < 4:
                self._connection.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS error_records (
                        error_id TEXT PRIMARY KEY,
                        title TEXT NOT NULL,
                        details TEXT NOT NULL DEFAULT '',
                        source TEXT NOT NULL,
                        created_at TEXT NOT NULL,
                        metadata_json TEXT NOT NULL DEFAULT '{}'
                    );
                    CREATE INDEX IF NOT EXISTS error_records_created_idx
                        ON error_records(created_at DESC);
                    CREATE TABLE IF NOT EXISTS solutions (
                        solution_id TEXT PRIMARY KEY,
                        error_id TEXT NOT NULL REFERENCES error_records(error_id) ON DELETE CASCADE,
                        details TEXT NOT NULL,
                        status TEXT NOT NULL CHECK (status IN ('attempted', 'verified', 'failed')),
                        evidence TEXT NOT NULL DEFAULT '',
                        created_at TEXT NOT NULL,
                        verified_at TEXT
                    );
                    CREATE INDEX IF NOT EXISTS solutions_error_created_idx
                        ON solutions(error_id, created_at DESC);
                    CREATE TABLE IF NOT EXISTS solution_events (
                        event_id TEXT PRIMARY KEY,
                        solution_id TEXT NOT NULL
                            REFERENCES solutions(solution_id) ON DELETE CASCADE,
                        event_type TEXT NOT NULL CHECK (
                            event_type IN ('attempted', 'verified', 'failed')
                        ),
                        evidence TEXT NOT NULL DEFAULT '',
                        created_at TEXT NOT NULL
                    );
                    CREATE INDEX IF NOT EXISTS solution_events_solution_created_idx
                        ON solution_events(solution_id, created_at);
                    PRAGMA user_version = 4;
                    """
                )
            if version < 5:
                self._connection.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS maintenance_runs (
                        run_id TEXT PRIMARY KEY,
                        performed_at TEXT NOT NULL,
                        integrity_ok INTEGER NOT NULL CHECK (integrity_ok IN (0, 1)),
                        fts_ok INTEGER NOT NULL CHECK (fts_ok IN (0, 1)),
                        memories_checked INTEGER NOT NULL,
                        duplicate_groups_json TEXT NOT NULL,
                        notes TEXT NOT NULL DEFAULT ''
                    );
                    CREATE INDEX IF NOT EXISTS maintenance_runs_time_idx
                        ON maintenance_runs(performed_at DESC);
                    PRAGMA user_version = 5;
                    """
                )
            if version < 6:
                self._connection.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS memory_change_receipts (
                        receipt_id TEXT PRIMARY KEY,
                        operation TEXT NOT NULL CHECK (
                            operation IN ('created', 'corrected', 'imported')
                        ),
                        before_memory_id TEXT REFERENCES memories(memory_id) ON DELETE CASCADE,
                        after_memory_id TEXT REFERENCES memories(memory_id) ON DELETE CASCADE,
                        diff TEXT NOT NULL,
                        source TEXT NOT NULL,
                        created_at TEXT NOT NULL,
                        CHECK (before_memory_id IS NOT NULL OR after_memory_id IS NOT NULL)
                    );
                    CREATE INDEX IF NOT EXISTS memory_change_receipts_before_idx
                        ON memory_change_receipts(before_memory_id, created_at);
                    CREATE INDEX IF NOT EXISTS memory_change_receipts_after_idx
                        ON memory_change_receipts(after_memory_id, created_at);
                    CREATE TABLE IF NOT EXISTS work_history_events (
                        event_id TEXT PRIMARY KEY,
                        project_id TEXT REFERENCES projects(project_id) ON DELETE SET NULL,
                        task_id TEXT REFERENCES tasks(task_id) ON DELETE SET NULL,
                        event_date TEXT NOT NULL,
                        event_type TEXT NOT NULL,
                        summary TEXT NOT NULL,
                        details TEXT NOT NULL DEFAULT '',
                        source TEXT NOT NULL,
                        trust TEXT NOT NULL CHECK (trust IN (
                            'user_confirmed', 'verified', 'unverified', 'untrusted'
                        )),
                        created_at TEXT NOT NULL,
                        metadata_json TEXT NOT NULL DEFAULT '{}'
                    );
                    CREATE INDEX IF NOT EXISTS work_history_date_created_idx
                        ON work_history_events(event_date DESC, created_at DESC);
                    CREATE INDEX IF NOT EXISTS work_history_project_date_idx
                        ON work_history_events(project_id, event_date DESC);
                    PRAGMA user_version = 6;
                    """
                )

    @property
    def schema_version(self) -> int:
        with self._lock:
            return int(self._connection.execute("PRAGMA user_version").fetchone()[0])

    @staticmethod
    def _row_to_memory(row: sqlite3.Row) -> Memory:
        return Memory(
            memory_id=row["memory_id"],
            content=row["content"],
            category=row["category"],
            source=row["source"],
            trust=row["trust"],
            status=row["status"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            metadata=json.loads(row["metadata_json"]),
            supersedes_id=row["supersedes_id"],
        )

    @staticmethod
    def _row_to_memory_change_receipt(row: sqlite3.Row) -> MemoryChangeReceipt:
        return MemoryChangeReceipt(
            receipt_id=row["receipt_id"],
            operation=row["operation"],
            before_memory_id=row["before_memory_id"],
            after_memory_id=row["after_memory_id"],
            diff=row["diff"],
            source=row["source"],
            created_at=row["created_at"],
        )

    @staticmethod
    def _row_to_work_event(row: sqlite3.Row) -> WorkEvent:
        return WorkEvent(
            event_id=row["event_id"],
            project_id=row["project_id"],
            task_id=row["task_id"],
            event_date=row["event_date"],
            event_type=row["event_type"],
            summary=row["summary"],
            details=row["details"],
            source=row["source"],
            trust=row["trust"],
            created_at=row["created_at"],
            metadata=json.loads(row["metadata_json"]),
        )

    def add_memory(
        self,
        content: str,
        *,
        category: str = "note",
        source: str = "agent",
        trust: str = "unverified",
        metadata: dict[str, Any] | None = None,
    ) -> Memory:
        """Store a new memory and its provenance without evaluating its content."""
        if not isinstance(content, str) or not content.strip():
            raise ValueError("Memory content must be a non-empty string.")
        reject_possible_secret(content, field="memory content")
        if not category.strip() or not source.strip():
            raise ValueError("Category and source must be non-empty.")
        if trust not in _TRUST_LEVELS:
            raise ValueError(f"trust must be one of: {', '.join(sorted(_TRUST_LEVELS))}")
        data = {} if metadata is None else metadata
        if not isinstance(data, dict):
            raise ValueError("metadata must be a JSON object.")
        metadata_json = json.dumps(data, ensure_ascii=False, sort_keys=True)
        reject_possible_secret(metadata_json, field="memory metadata")
        now = _utc_now()
        memory_id = str(uuid.uuid4())
        with self._lock, self._connection:
            cursor = self._connection.execute(
                """
                INSERT INTO memories
                    (memory_id, content, category, source, trust, created_at, updated_at,
                     metadata_json, supersedes_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, NULL)
                """,
                (
                    memory_id,
                    content.strip(),
                    category.strip(),
                    source.strip(),
                    trust,
                    now,
                    now,
                    metadata_json,
                ),
            )
            self._connection.execute(
                """
                INSERT INTO memory_change_receipts (
                    receipt_id, operation, after_memory_id, diff, source, created_at
                ) VALUES (?, 'created', ?, ?, ?, ?)
                """,
                (
                    str(uuid.uuid4()),
                    memory_id,
                    "\n".join(f"+{line}" for line in content.strip().splitlines()),
                    source.strip(),
                    now,
                ),
            )
            row = self._connection.execute(
                "SELECT * FROM memories WHERE row_id = ?", (cursor.lastrowid,)
            ).fetchone()
        return self._row_to_memory(row)

    def get_memory(self, memory_id: str) -> Memory:
        with self._lock:
            row = self._connection.execute(
                "SELECT * FROM memories WHERE memory_id = ?", (memory_id,)
            ).fetchone()
        if row is None:
            raise KeyError(f"Memory not found: {memory_id}")
        return self._row_to_memory(row)

    def correct_memory(
        self,
        memory_id: str,
        content: str,
        *,
        category: str | None = None,
        source: str = "user",
        trust: str = "user_confirmed",
        metadata: dict[str, Any] | None = None,
    ) -> Memory:
        """Add a corrected record and supersede the prior active record atomically."""
        if not isinstance(content, str) or not content.strip():
            raise ValueError("Memory content must be a non-empty string.")
        reject_possible_secret(content, field="corrected memory content")
        if not source.strip():
            raise ValueError("Source must be non-empty.")
        if trust not in _TRUST_LEVELS:
            raise ValueError(f"trust must be one of: {', '.join(sorted(_TRUST_LEVELS))}")
        data = {} if metadata is None else metadata
        if not isinstance(data, dict):
            raise ValueError("metadata must be a JSON object.")
        metadata_json = json.dumps(data, ensure_ascii=False, sort_keys=True)
        reject_possible_secret(metadata_json, field="memory metadata")
        now = _utc_now()
        new_id = str(uuid.uuid4())
        with self._lock, self._connection:
            original = self._connection.execute(
                "SELECT * FROM memories WHERE memory_id = ?", (memory_id,)
            ).fetchone()
            if original is None:
                raise KeyError(f"Memory not found: {memory_id}")
            if original["status"] != "active":
                raise ValueError("Only an active memory can be corrected.")
            new_category = category.strip() if category else original["category"]
            if not new_category:
                raise ValueError("Category must be non-empty.")
            cursor = self._connection.execute(
                """
                INSERT INTO memories
                    (memory_id, content, category, source, trust, created_at, updated_at,
                     metadata_json, supersedes_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    new_id,
                    content.strip(),
                    new_category,
                    source.strip(),
                    trust,
                    now,
                    now,
                    metadata_json,
                    memory_id,
                ),
            )
            self._connection.execute(
                "UPDATE memories SET status = 'superseded', updated_at = ? WHERE memory_id = ?",
                (now, memory_id),
            )
            diff = "\n".join(
                difflib.unified_diff(
                    original["content"].splitlines(),
                    content.strip().splitlines(),
                    fromfile=memory_id,
                    tofile=new_id,
                    lineterm="",
                )
            )
            self._connection.execute(
                """
                INSERT INTO memory_change_receipts (
                    receipt_id, operation, before_memory_id, after_memory_id,
                    diff, source, created_at
                ) VALUES (?, 'corrected', ?, ?, ?, ?, ?)
                """,
                (str(uuid.uuid4()), memory_id, new_id, diff, source.strip(), now),
            )
            row = self._connection.execute(
                "SELECT * FROM memories WHERE row_id = ?", (cursor.lastrowid,)
            ).fetchone()
        return self._row_to_memory(row)

    def memory_change_receipts(self, memory_id: str | None = None) -> list[MemoryChangeReceipt]:
        with self._lock:
            if memory_id is not None:
                exists = self._connection.execute(
                    "SELECT 1 FROM memories WHERE memory_id = ?", (memory_id,)
                ).fetchone()
                if exists is None:
                    raise KeyError(f"Memory not found: {memory_id}")
                rows = self._connection.execute(
                    """
                    SELECT * FROM memory_change_receipts
                    WHERE before_memory_id = ? OR after_memory_id = ?
                    ORDER BY created_at, receipt_id
                    """,
                    (memory_id, memory_id),
                ).fetchall()
            else:
                rows = self._connection.execute(
                    "SELECT * FROM memory_change_receipts ORDER BY created_at, receipt_id"
                ).fetchall()
        return [self._row_to_memory_change_receipt(row) for row in rows]

    def record_work_event(
        self,
        event_type: str,
        summary: str,
        *,
        details: str = "",
        project_id: str | None = None,
        task_id: str | None = None,
        event_date: str | None = None,
        source: str = "user",
        trust: str = "user_confirmed",
        metadata: dict[str, Any] | None = None,
    ) -> WorkEvent:
        if not all(
            isinstance(value, str) and value.strip() for value in (event_type, summary, source)
        ):
            raise ValueError("event_type, summary, and source must be non-empty strings.")
        if not isinstance(details, str) or trust not in _TRUST_LEVELS:
            raise ValueError("details must be text and trust must be a supported level.")
        for field, value in (
            ("event type", event_type),
            ("summary", summary),
            ("details", details),
            ("source", source),
        ):
            reject_possible_secret(value, field=f"work-history {field}")
        work_day = event_date or _utc_now()[:10]
        try:
            if date.fromisoformat(work_day).isoformat() != work_day:
                raise ValueError
        except ValueError as exc:
            raise ValueError("event_date must use YYYY-MM-DD.") from exc
        data = {} if metadata is None else metadata
        if not isinstance(data, dict):
            raise ValueError("metadata must be a JSON object.")
        metadata_json = json.dumps(data, ensure_ascii=False, sort_keys=True)
        reject_possible_secret(metadata_json, field="work-history metadata")
        now = _utc_now()
        event_id = str(uuid.uuid4())
        with self._lock, self._connection:
            self._connection.execute(
                """
                INSERT INTO work_history_events (
                    event_id, project_id, task_id, event_date, event_type, summary,
                    details, source, trust, created_at, metadata_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event_id,
                    project_id,
                    task_id,
                    work_day,
                    event_type.strip(),
                    summary.strip(),
                    details.strip(),
                    source.strip(),
                    trust,
                    now,
                    metadata_json,
                ),
            )
            row = self._connection.execute(
                "SELECT * FROM work_history_events WHERE event_id = ?", (event_id,)
            ).fetchone()
        return self._row_to_work_event(row)

    def work_history(
        self,
        *,
        start_date: str | None = None,
        end_date: str | None = None,
        project_id: str | None = None,
        limit: int = 100,
    ) -> list[WorkEvent]:
        if not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000.")
        filters: list[str] = []
        parameters: list[Any] = []
        for value, operator in ((start_date, ">="), (end_date, "<=")):
            if value is not None:
                try:
                    if date.fromisoformat(value).isoformat() != value:
                        raise ValueError
                except ValueError as exc:
                    raise ValueError("History dates must use YYYY-MM-DD.") from exc
                filters.append(f"event_date {operator} ?")
                parameters.append(value)
        if project_id is not None:
            filters.append("project_id = ?")
            parameters.append(project_id)
        where = f"WHERE {' AND '.join(filters)}" if filters else ""
        parameters.append(limit)
        with self._lock:
            rows = self._connection.execute(
                f"SELECT * FROM work_history_events {where} "
                "ORDER BY event_date DESC, created_at DESC, event_id DESC LIMIT ?",
                parameters,
            ).fetchall()
        return [self._row_to_work_event(row) for row in rows]

    def delete_memory(self, memory_id: str, *, confirm: bool = False) -> bool:
        if confirm is not True:
            raise ValueError("Explicit confirmation is required to delete a memory.")
        with self._lock, self._connection:
            exists = self._connection.execute(
                "SELECT 1 FROM memories WHERE memory_id = ?", (memory_id,)
            ).fetchone()
            if exists is None:
                raise KeyError(f"Memory not found: {memory_id}")
            self._connection.execute(
                "UPDATE memories SET supersedes_id = NULL WHERE supersedes_id = ?",
                (memory_id,),
            )
            self._connection.execute("DELETE FROM memories WHERE memory_id = ?", (memory_id,))
        return True

    def reset_all(self, *, confirm: bool = False) -> dict[str, int]:
        if confirm is not True:
            raise ValueError("Explicit confirmation is required to reset all stored data.")
        table_names = (
            "memories",
            "memory_change_receipts",
            "projects",
            "tasks",
            "checkpoints",
            "error_records",
            "solutions",
            "work_history_events",
        )
        with self._lock, self._connection:
            counts = {
                table: int(self._connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])
                for table in table_names
            }
            self._connection.execute("UPDATE memories SET supersedes_id = NULL")
            self._connection.execute("DELETE FROM memories")
            self._connection.execute("DELETE FROM projects")
            self._connection.execute("DELETE FROM error_records")
            self._connection.execute("DELETE FROM maintenance_runs")
            self._connection.execute("DELETE FROM work_history_events")
        return counts

    def link_memories(
        self, source_id: str, target_id: str, relation: str = "related"
    ) -> MemoryRelationship:
        if source_id == target_id:
            raise ValueError("A memory cannot be related to itself.")
        if not re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", relation):
            raise ValueError("relation must be a lowercase identifier of at most 64 characters.")
        now = _utc_now()
        with self._lock, self._connection:
            for memory_id in (source_id, target_id):
                exists = self._connection.execute(
                    "SELECT 1 FROM memories WHERE memory_id = ?", (memory_id,)
                ).fetchone()
                if exists is None:
                    raise KeyError(f"Memory not found: {memory_id}")
            self._connection.execute(
                """
                INSERT INTO memory_relationships(source_id, target_id, relation, created_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(source_id, target_id, relation) DO NOTHING
                """,
                (source_id, target_id, relation, now),
            )
            row = self._connection.execute(
                """
                SELECT source_id, target_id, relation, created_at
                FROM memory_relationships
                WHERE source_id = ? AND target_id = ? AND relation = ?
                """,
                (source_id, target_id, relation),
            ).fetchone()
        return MemoryRelationship(*row)

    def relationships_for(self, memory_id: str) -> list[MemoryRelationship]:
        with self._lock:
            exists = self._connection.execute(
                "SELECT 1 FROM memories WHERE memory_id = ?", (memory_id,)
            ).fetchone()
            if exists is None:
                raise KeyError(f"Memory not found: {memory_id}")
            rows = self._connection.execute(
                """
                SELECT source_id, target_id, relation, created_at
                FROM memory_relationships
                WHERE source_id = ? OR target_id = ?
                ORDER BY created_at, source_id, target_id, relation
                """,
                (memory_id, memory_id),
            ).fetchall()
        return [MemoryRelationship(*row) for row in rows]

    @staticmethod
    def _row_to_project(row: sqlite3.Row) -> Project:
        return Project(
            project_id=row["project_id"],
            name=row["name"],
            summary=row["summary"],
            status=row["status"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            metadata=json.loads(row["metadata_json"]),
        )

    @staticmethod
    def _row_to_task(row: sqlite3.Row) -> Task:
        return Task(
            task_id=row["task_id"],
            project_id=row["project_id"],
            title=row["title"],
            details=row["details"],
            status=row["status"],
            due_at=row["due_at"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            metadata=json.loads(row["metadata_json"]),
        )

    @staticmethod
    def _row_to_checkpoint(row: sqlite3.Row) -> Checkpoint:
        return Checkpoint(
            checkpoint_id=row["checkpoint_id"],
            project_id=row["project_id"],
            title=row["title"],
            details=row["details"],
            evidence=row["evidence"],
            verified=bool(row["verified"]),
            created_at=row["created_at"],
        )

    @staticmethod
    def _row_to_error(row: sqlite3.Row) -> ErrorRecord:
        return ErrorRecord(
            error_id=row["error_id"],
            title=row["title"],
            details=row["details"],
            source=row["source"],
            created_at=row["created_at"],
            metadata=json.loads(row["metadata_json"]),
        )

    @staticmethod
    def _row_to_solution(row: sqlite3.Row) -> SolutionRecord:
        return SolutionRecord(
            solution_id=row["solution_id"],
            error_id=row["error_id"],
            details=row["details"],
            status=row["status"],
            evidence=row["evidence"],
            created_at=row["created_at"],
            verified_at=row["verified_at"],
        )

    def record_error(
        self,
        title: str,
        *,
        details: str = "",
        source: str,
        metadata: dict[str, Any] | None = None,
    ) -> ErrorRecord:
        if not isinstance(title, str) or not title.strip():
            raise ValueError("Error title must be non-empty.")
        if not isinstance(details, str) or not isinstance(source, str) or not source.strip():
            raise ValueError("Error details and source must be text; source must be non-empty.")
        data = {} if metadata is None else metadata
        if not isinstance(data, dict):
            raise ValueError("metadata must be a JSON object.")
        metadata_json = json.dumps(data, ensure_ascii=False, sort_keys=True)
        reject_possible_secret(title, field="error title")
        reject_possible_secret(details, field="error details")
        reject_possible_secret(source, field="error source")
        reject_possible_secret(metadata_json, field="error metadata")
        error_id, now = str(uuid.uuid4()), _utc_now()
        with self._lock, self._connection:
            self._connection.execute(
                """
                INSERT INTO error_records(
                    error_id, title, details, source, created_at, metadata_json
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    error_id,
                    title.strip(),
                    details,
                    source.strip(),
                    now,
                    metadata_json,
                ),
            )
            row = self._connection.execute(
                "SELECT * FROM error_records WHERE error_id = ?", (error_id,)
            ).fetchone()
        return self._row_to_error(row)

    def get_error(self, error_id: str) -> ErrorRecord:
        with self._lock:
            row = self._connection.execute(
                "SELECT * FROM error_records WHERE error_id = ?", (error_id,)
            ).fetchone()
        if row is None:
            raise KeyError(f"Error record not found: {error_id}")
        return self._row_to_error(row)

    def list_errors(self, limit: int = 100) -> list[ErrorRecord]:
        if not isinstance(limit, int) or not 1 <= limit <= 1000:
            raise ValueError("limit must be between 1 and 1000.")
        with self._lock:
            rows = self._connection.execute(
                "SELECT * FROM error_records ORDER BY created_at DESC, error_id LIMIT ?",
                (limit,),
            ).fetchall()
        return [self._row_to_error(row) for row in rows]

    def record_solution(
        self, error_id: str, details: str, *, status: str = "attempted"
    ) -> SolutionRecord:
        if not isinstance(details, str) or not details.strip():
            raise ValueError("Solution details must be non-empty.")
        if status not in {"attempted", "failed"}:
            raise ValueError("Initial solution status must be attempted or failed.")
        reject_possible_secret(details, field="solution details")
        solution_id, now = str(uuid.uuid4()), _utc_now()
        with self._lock, self._connection:
            error = self._connection.execute(
                "SELECT 1 FROM error_records WHERE error_id = ?", (error_id,)
            ).fetchone()
            if error is None:
                raise KeyError(f"Error record not found: {error_id}")
            self._connection.execute(
                """
                INSERT INTO solutions(solution_id, error_id, details, status, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (solution_id, error_id, details.strip(), status, now),
            )
            self._connection.execute(
                """
                INSERT INTO solution_events(event_id, solution_id, event_type, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (str(uuid.uuid4()), solution_id, status, now),
            )
            row = self._connection.execute(
                "SELECT * FROM solutions WHERE solution_id = ?", (solution_id,)
            ).fetchone()
        return self._row_to_solution(row)

    def verify_solution(self, solution_id: str, *, evidence: str) -> SolutionRecord:
        if not isinstance(evidence, str) or not evidence.strip():
            raise ValueError("Verification evidence must be non-empty.")
        reject_possible_secret(evidence, field="solution verification evidence")
        now = _utc_now()
        with self._lock, self._connection:
            row = self._connection.execute(
                "SELECT * FROM solutions WHERE solution_id = ?", (solution_id,)
            ).fetchone()
            if row is None:
                raise KeyError(f"Solution record not found: {solution_id}")
            self._connection.execute(
                """
                UPDATE solutions
                SET status = 'verified', evidence = ?, verified_at = ?
                WHERE solution_id = ?
                """,
                (evidence.strip(), now, solution_id),
            )
            self._connection.execute(
                """
                INSERT INTO solution_events(event_id, solution_id, event_type, evidence, created_at)
                VALUES (?, ?, 'verified', ?, ?)
                """,
                (str(uuid.uuid4()), solution_id, evidence.strip(), now),
            )
            updated = self._connection.execute(
                "SELECT * FROM solutions WHERE solution_id = ?", (solution_id,)
            ).fetchone()
        return self._row_to_solution(updated)

    def list_solutions(self, error_id: str) -> list[SolutionRecord]:
        with self._lock:
            error = self._connection.execute(
                "SELECT 1 FROM error_records WHERE error_id = ?", (error_id,)
            ).fetchone()
            if error is None:
                raise KeyError(f"Error record not found: {error_id}")
            rows = self._connection.execute(
                "SELECT * FROM solutions WHERE error_id = ? ORDER BY created_at DESC, solution_id",
                (error_id,),
            ).fetchall()
        return [self._row_to_solution(row) for row in rows]

    def list_solution_events(self, solution_id: str) -> list[dict[str, str]]:
        with self._lock:
            solution = self._connection.execute(
                "SELECT 1 FROM solutions WHERE solution_id = ?", (solution_id,)
            ).fetchone()
            if solution is None:
                raise KeyError(f"Solution record not found: {solution_id}")
            rows = self._connection.execute(
                """
                SELECT event_type, evidence, created_at FROM solution_events
                WHERE solution_id = ? ORDER BY rowid
                """,
                (solution_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def create_project(
        self, name: str, *, summary: str = "", metadata: dict[str, Any] | None = None
    ) -> Project:
        if not isinstance(name, str) or not name.strip() or len(name.strip()) > 200:
            raise ValueError("Project name must contain 1 to 200 characters.")
        if not isinstance(summary, str):
            raise ValueError("Project summary must be text.")
        data = {} if metadata is None else metadata
        if not isinstance(data, dict):
            raise ValueError("metadata must be a JSON object.")
        metadata_json = json.dumps(data, ensure_ascii=False, sort_keys=True)
        reject_possible_secret(name, field="project name")
        reject_possible_secret(summary, field="project summary")
        reject_possible_secret(metadata_json, field="project metadata")
        now = _utc_now()
        project_id = str(uuid.uuid4())
        with self._lock, self._connection:
            try:
                self._connection.execute(
                    """
                    INSERT INTO projects
                        (project_id, name, summary, created_at, updated_at, metadata_json)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        project_id,
                        name.strip(),
                        summary,
                        now,
                        now,
                        metadata_json,
                    ),
                )
            except sqlite3.IntegrityError as exc:
                if "projects.name" in str(exc):
                    raise ValueError("A project with that name already exists.") from exc
                raise
            row = self._connection.execute(
                "SELECT * FROM projects WHERE project_id = ?", (project_id,)
            ).fetchone()
        return self._row_to_project(row)

    def get_project(self, project_id: str) -> Project:
        with self._lock:
            row = self._connection.execute(
                "SELECT * FROM projects WHERE project_id = ?", (project_id,)
            ).fetchone()
        if row is None:
            raise KeyError(f"Project not found: {project_id}")
        return self._row_to_project(row)

    def create_task(
        self,
        project_id: str,
        title: str,
        *,
        details: str = "",
        status: str = "pending",
        due_at: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> Task:
        if not isinstance(title, str) or not title.strip():
            raise ValueError("Task title must be non-empty.")
        if status not in {"pending", "in_progress", "blocked", "completed", "cancelled"}:
            raise ValueError("Unsupported task status.")
        if not isinstance(details, str) or (due_at is not None and not isinstance(due_at, str)):
            raise ValueError("Task details and due date must be text.")
        data = {} if metadata is None else metadata
        if not isinstance(data, dict):
            raise ValueError("metadata must be a JSON object.")
        metadata_json = json.dumps(data, ensure_ascii=False, sort_keys=True)
        reject_possible_secret(title, field="task title")
        reject_possible_secret(details, field="task details")
        reject_possible_secret(due_at or "", field="task due date")
        reject_possible_secret(metadata_json, field="task metadata")
        now = _utc_now()
        task_id = str(uuid.uuid4())
        with self._lock, self._connection:
            project = self._connection.execute(
                "SELECT 1 FROM projects WHERE project_id = ?", (project_id,)
            ).fetchone()
            if project is None:
                raise KeyError(f"Project not found: {project_id}")
            self._connection.execute(
                """
                INSERT INTO tasks
                    (task_id, project_id, title, details, status, due_at,
                     created_at, updated_at, metadata_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    task_id,
                    project_id,
                    title.strip(),
                    details,
                    status,
                    due_at,
                    now,
                    now,
                    metadata_json,
                ),
            )
            row = self._connection.execute(
                "SELECT * FROM tasks WHERE task_id = ?", (task_id,)
            ).fetchone()
        return self._row_to_task(row)

    def update_task(self, task_id: str, *, status: str | None = None) -> Task:
        if status is not None and status not in {
            "pending",
            "in_progress",
            "blocked",
            "completed",
            "cancelled",
        }:
            raise ValueError("Unsupported task status.")
        with self._lock, self._connection:
            exists = self._connection.execute(
                "SELECT 1 FROM tasks WHERE task_id = ?", (task_id,)
            ).fetchone()
            if exists is None:
                raise KeyError(f"Task not found: {task_id}")
            if status is not None:
                self._connection.execute(
                    "UPDATE tasks SET status = ?, updated_at = ? WHERE task_id = ?",
                    (status, _utc_now(), task_id),
                )
            row = self._connection.execute(
                "SELECT * FROM tasks WHERE task_id = ?", (task_id,)
            ).fetchone()
        return self._row_to_task(row)

    def list_tasks(self, project_id: str) -> list[Task]:
        with self._lock:
            project = self._connection.execute(
                "SELECT 1 FROM projects WHERE project_id = ?", (project_id,)
            ).fetchone()
            if project is None:
                raise KeyError(f"Project not found: {project_id}")
            rows = self._connection.execute(
                "SELECT * FROM tasks WHERE project_id = ? ORDER BY created_at, task_id",
                (project_id,),
            ).fetchall()
        return [self._row_to_task(row) for row in rows]

    def add_checkpoint(
        self,
        project_id: str,
        title: str,
        *,
        details: str = "",
        evidence: str = "",
        verified: bool = False,
    ) -> Checkpoint:
        if not isinstance(title, str) or not title.strip():
            raise ValueError("Checkpoint title must be non-empty.")
        if not all(isinstance(value, str) for value in (details, evidence)):
            raise ValueError("Checkpoint details and evidence must be text.")
        if not isinstance(verified, bool):
            raise ValueError("verified must be a boolean.")
        if verified and not evidence.strip():
            raise ValueError("A verified checkpoint requires evidence.")
        reject_possible_secret(title, field="checkpoint title")
        reject_possible_secret(details, field="checkpoint details")
        reject_possible_secret(evidence, field="checkpoint evidence")
        checkpoint_id = str(uuid.uuid4())
        now = _utc_now()
        with self._lock, self._connection:
            project = self._connection.execute(
                "SELECT 1 FROM projects WHERE project_id = ?", (project_id,)
            ).fetchone()
            if project is None:
                raise KeyError(f"Project not found: {project_id}")
            self._connection.execute(
                """
                INSERT INTO checkpoints
                    (checkpoint_id, project_id, title, details, evidence, verified, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (checkpoint_id, project_id, title.strip(), details, evidence, int(verified), now),
            )
            row = self._connection.execute(
                "SELECT * FROM checkpoints WHERE checkpoint_id = ?", (checkpoint_id,)
            ).fetchone()
        return self._row_to_checkpoint(row)

    def list_checkpoints(self, project_id: str) -> list[Checkpoint]:
        with self._lock:
            project = self._connection.execute(
                "SELECT 1 FROM projects WHERE project_id = ?", (project_id,)
            ).fetchone()
            if project is None:
                raise KeyError(f"Project not found: {project_id}")
            rows = self._connection.execute(
                """
                SELECT * FROM checkpoints WHERE project_id = ?
                ORDER BY created_at DESC, checkpoint_id
                """,
                (project_id,),
            ).fetchall()
        return [self._row_to_checkpoint(row) for row in rows]

    def last_verified_checkpoint(self, project_id: str) -> Checkpoint | None:
        with self._lock:
            project = self._connection.execute(
                "SELECT 1 FROM projects WHERE project_id = ?", (project_id,)
            ).fetchone()
            if project is None:
                raise KeyError(f"Project not found: {project_id}")
            row = self._connection.execute(
                """
                SELECT * FROM checkpoints
                WHERE project_id = ? AND verified = 1
                ORDER BY created_at DESC, checkpoint_id DESC
                LIMIT 1
                """,
                (project_id,),
            ).fetchone()
        return self._row_to_checkpoint(row) if row is not None else None

    def run_maintenance(self) -> MaintenanceReport:
        """Run non-destructive integrity and duplicate checks; never delete memories."""
        with self._lock:
            memory_rows = self._connection.execute(
                "SELECT memory_id, content FROM memories WHERE status = 'active' ORDER BY memory_id"
            ).fetchall()
            integrity_rows = self._connection.execute("PRAGMA integrity_check").fetchall()
            foreign_key_rows = self._connection.execute("PRAGMA foreign_key_check").fetchall()
            integrity_ok = [str(row[0]) for row in integrity_rows] == [
                "ok"
            ] and not foreign_key_rows
            try:
                self._connection.execute(
                    "INSERT INTO memory_fts(memory_fts) VALUES ('integrity-check')"
                )
                fts_ok = True
            except sqlite3.DatabaseError:
                fts_ok = False
            groups: dict[str, list[str]] = {}
            for row in memory_rows:
                normalized = " ".join(str(row["content"]).split()).casefold()
                groups.setdefault(normalized, []).append(str(row["memory_id"]))
            duplicates = [sorted(ids) for ids in groups.values() if len(ids) > 1]
            duplicates.sort(key=lambda ids: tuple(ids))
            now, run_id = _utc_now(), str(uuid.uuid4())
            with self._connection:
                self._connection.execute(
                    """
                    INSERT INTO maintenance_runs
                        (run_id, performed_at, integrity_ok, fts_ok,
                         memories_checked, duplicate_groups_json)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        run_id,
                        now,
                        int(integrity_ok),
                        int(fts_ok),
                        len(memory_rows),
                        json.dumps(duplicates, ensure_ascii=False),
                    ),
                )
        return MaintenanceReport(
            run_id=run_id,
            performed_at=now,
            integrity_ok=integrity_ok,
            fts_ok=fts_ok,
            memories_checked=len(memory_rows),
            duplicate_groups=duplicates,
        )

    def maintenance_history(self, *, limit: int = 20) -> list[MaintenanceReport]:
        if not 1 <= limit <= 100:
            raise ValueError("limit must be between 1 and 100.")
        with self._lock:
            rows = self._connection.execute(
                "SELECT * FROM maintenance_runs ORDER BY performed_at DESC LIMIT ?", (limit,)
            ).fetchall()
        return [
            MaintenanceReport(
                run_id=row["run_id"],
                performed_at=row["performed_at"],
                integrity_ok=bool(row["integrity_ok"]),
                fts_ok=bool(row["fts_ok"]),
                memories_checked=int(row["memories_checked"]),
                duplicate_groups=json.loads(row["duplicate_groups_json"]),
            )
            for row in rows
        ]

    def export_memories(
        self,
        destination: str | os.PathLike[str],
        *,
        include_history: bool = False,
    ) -> dict[str, Any]:
        """Write a private, non-overwriting JSON bundle of memories and their links."""
        if not isinstance(include_history, bool):
            raise ValueError("include_history must be a boolean.")
        target = Path(destination).expanduser().resolve()
        if target == self.path:
            raise ValueError("Export destination must differ from the active database.")
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with self._lock:
            where = "" if include_history else "WHERE status = 'active'"
            rows = self._connection.execute(
                f"SELECT * FROM memories {where} ORDER BY created_at, memory_id"
            ).fetchall()
            memories = [self._row_to_memory(row) for row in rows]
            exported_ids = {memory.memory_id for memory in memories}
            relationship_rows = self._connection.execute(
                "SELECT * FROM memory_relationships ORDER BY created_at, source_id, target_id"
            ).fetchall()
            relationships = [
                {
                    "source_id": row["source_id"],
                    "target_id": row["target_id"],
                    "relation": row["relation"],
                    "created_at": row["created_at"],
                }
                for row in relationship_rows
                if row["source_id"] in exported_ids and row["target_id"] in exported_ids
            ]
            receipt_rows = self._connection.execute(
                "SELECT * FROM memory_change_receipts ORDER BY created_at, receipt_id"
            ).fetchall()
            receipts = [
                {
                    "operation": row["operation"],
                    "before_memory_id": row["before_memory_id"],
                    "after_memory_id": row["after_memory_id"],
                    "diff": row["diff"],
                    "source": row["source"],
                    "created_at": row["created_at"],
                }
                for row in receipt_rows
                if (row["before_memory_id"] is None or row["before_memory_id"] in exported_ids)
                and (row["after_memory_id"] is None or row["after_memory_id"] in exported_ids)
            ]
        bundle = {
            "format": "continuvault.memories.v1",
            "bundle_id": str(uuid.uuid4()),
            "exported_at": _utc_now(),
            "memories": [
                {
                    "memory_id": memory.memory_id,
                    "content": memory.content,
                    "category": memory.category,
                    "source": memory.source,
                    "trust": memory.trust,
                    "status": memory.status,
                    "created_at": memory.created_at,
                    "updated_at": memory.updated_at,
                    "metadata": memory.metadata,
                    "supersedes_id": memory.supersedes_id,
                }
                for memory in memories
            ],
            "relationships": relationships,
            "receipts": receipts,
        }
        descriptor = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as output:
                json.dump(bundle, output, ensure_ascii=False, indent=2)
                output.write("\n")
        except BaseException:
            target.unlink(missing_ok=True)
            raise
        return {
            "path": str(target),
            "bundle_id": bundle["bundle_id"],
            "memory_count": len(memories),
            "relationship_count": len(relationships),
        }

    def import_memories(
        self,
        source: str | os.PathLike[str],
        *,
        preserve_trust: bool = False,
    ) -> dict[str, Any]:
        """Import a JSON bundle atomically; external trust is discarded by default."""
        if not isinstance(preserve_trust, bool):
            raise ValueError("preserve_trust must be a boolean.")
        source_path = Path(source).expanduser().resolve(strict=True)
        if source_path.stat().st_size > 25_000_000:
            raise ValueError("Import bundle exceeds the 25 MB size limit.")
        try:
            bundle = json.loads(source_path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError("Import bundle is not valid UTF-8 JSON.") from exc
        if not isinstance(bundle, dict) or bundle.get("format") != "continuvault.memories.v1":
            raise ValueError("Unsupported import bundle format.")
        bundle_id = bundle.get("bundle_id")
        records = bundle.get("memories")
        links = bundle.get("relationships", [])
        receipts = bundle.get("receipts", [])
        if not isinstance(bundle_id, str) or not bundle_id or not isinstance(records, list):
            raise ValueError("Import bundle is missing its ID or memory list.")
        if (
            len(records) > 10_000
            or not isinstance(links, list)
            or len(links) > 50_000
            or not isinstance(receipts, list)
            or len(receipts) > 50_000
        ):
            raise ValueError("Import bundle exceeds record limits.")

        old_ids: set[str] = set()
        for record in records:
            if not isinstance(record, dict):
                raise ValueError("Every imported memory must be an object.")
            required = ("memory_id", "content", "category", "source", "trust", "status")
            if any(not isinstance(record.get(key), str) or not record[key] for key in required):
                raise ValueError("Imported memory is missing required string fields.")
            if record["memory_id"] in old_ids:
                raise ValueError("Import bundle contains duplicate memory IDs.")
            old_ids.add(record["memory_id"])
            if record["trust"] not in _TRUST_LEVELS:
                raise ValueError("Import bundle contains an invalid trust level.")
            if record["status"] not in {"active", "superseded", "deprecated"}:
                raise ValueError("Import bundle contains an invalid memory status.")
            if record.get("supersedes_id") is not None and not isinstance(
                record["supersedes_id"], str
            ):
                raise ValueError("Imported supersedes_id must be text or null.")
            if any(
                record.get(field) is not None and not isinstance(record[field], str)
                for field in ("created_at", "updated_at")
            ):
                raise ValueError("Imported timestamps must be strings or null.")
            if len(record["content"]) > 1_000_000 or not isinstance(
                record.get("metadata", {}), dict
            ):
                raise ValueError("Imported memory content or metadata is invalid.")
            reject_possible_secret(record["content"], field="imported memory content")
            reject_possible_secret(
                json.dumps(record.get("metadata", {}), ensure_ascii=False),
                field="imported memory metadata",
            )
        for link in links:
            if not isinstance(link, dict):
                raise ValueError("Import bundle contains an invalid memory relationship.")
            source_id = link.get("source_id")
            target_id = link.get("target_id")
            relation = link.get("relation")
            if (
                not isinstance(source_id, str)
                or source_id not in old_ids
                or not isinstance(target_id, str)
                or target_id not in old_ids
                or not isinstance(relation, str)
                or not relation.strip()
            ):
                raise ValueError("Import bundle contains an invalid memory relationship.")

        for receipt in receipts:
            if not isinstance(receipt, dict):
                raise ValueError("Import bundle contains an invalid memory change receipt.")
            operation = receipt.get("operation")
            before_id = receipt.get("before_memory_id")
            after_id = receipt.get("after_memory_id")
            if (
                not isinstance(operation, str)
                or operation not in {"created", "corrected", "imported"}
                or (
                    before_id is not None
                    and (not isinstance(before_id, str) or before_id not in old_ids)
                )
                or (
                    after_id is not None
                    and (not isinstance(after_id, str) or after_id not in old_ids)
                )
                or (before_id is None and after_id is None)
                or not isinstance(receipt.get("diff"), str)
                or not isinstance(receipt.get("source"), str)
                or not receipt["source"].strip()
            ):
                raise ValueError("Import bundle contains an invalid memory change receipt.")

        id_map = {old_id: str(uuid.uuid4()) for old_id in old_ids}
        imported_at = _utc_now()
        with self._lock, self._connection:
            for record in records:
                old_id = record["memory_id"]
                metadata = dict(record.get("metadata", {}))
                metadata.update(
                    {
                        "import_bundle_id": bundle_id,
                        "source_memory_id": old_id,
                        "source_memory_source": record["source"],
                    }
                )
                self._connection.execute(
                    """
                    INSERT INTO memories (
                        memory_id, content, category, source, trust, status,
                        created_at, updated_at, metadata_json, supersedes_id
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, NULL)
                    """,
                    (
                        id_map[old_id],
                        record["content"],
                        record["category"],
                        "json_import",
                        record["trust"] if preserve_trust else "untrusted",
                        record["status"],
                        record.get("created_at") or imported_at,
                        record.get("updated_at") or imported_at,
                        json.dumps(metadata, ensure_ascii=False),
                    ),
                )
            for record in records:
                parent = record.get("supersedes_id")
                if parent in id_map:
                    self._connection.execute(
                        "UPDATE memories SET supersedes_id = ? WHERE memory_id = ?",
                        (id_map[parent], id_map[record["memory_id"]]),
                    )
            for link in links:
                self._connection.execute(
                    """
                    INSERT INTO memory_relationships (source_id, target_id, relation, created_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        id_map[link["source_id"]],
                        id_map[link["target_id"]],
                        link["relation"],
                        link.get("created_at") or imported_at,
                    ),
                )
            for receipt in receipts:
                self._connection.execute(
                    """
                    INSERT INTO memory_change_receipts (
                        receipt_id, operation, before_memory_id, after_memory_id,
                        diff, source, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        str(uuid.uuid4()),
                        receipt["operation"],
                        id_map.get(receipt.get("before_memory_id")),
                        id_map.get(receipt.get("after_memory_id")),
                        receipt["diff"],
                        receipt["source"],
                        receipt.get("created_at") or imported_at,
                    ),
                )
            for record in records:
                self._connection.execute(
                    """
                    INSERT INTO memory_change_receipts (
                        receipt_id, operation, after_memory_id, diff, source, created_at
                    ) VALUES (?, 'imported', ?, ?, 'json_import', ?)
                    """,
                    (
                        str(uuid.uuid4()),
                        id_map[record["memory_id"]],
                        f"Imported source record {record['memory_id']} from bundle {bundle_id}.",
                        imported_at,
                    ),
                )
        return {
            "bundle_id": bundle_id,
            "imported_count": len(records),
            "relationship_count": len(links),
            "receipt_count": len(receipts) + len(records),
            "trust_preserved": preserve_trust,
            "memory_id_map": id_map,
        }

    @staticmethod
    def _validate_connection(
        connection: sqlite3.Connection, *, check_fts_integrity: bool = True
    ) -> dict[str, Any]:
        try:
            version = int(connection.execute("PRAGMA user_version").fetchone()[0])
            integrity = [str(row[0]) for row in connection.execute("PRAGMA integrity_check")]
            foreign_keys = connection.execute("PRAGMA foreign_key_check").fetchall()
            if check_fts_integrity:
                connection.execute("INSERT INTO memory_fts(memory_fts) VALUES ('integrity-check')")
            else:
                memory_count = int(
                    connection.execute("SELECT COUNT(*) FROM memories").fetchone()[0]
                )
                index_count = int(
                    connection.execute("SELECT COUNT(*) FROM memory_fts").fetchone()[0]
                )
                if memory_count != index_count:
                    raise ValueError("Read-only FTS row count does not match memory rows.")
            fts_ok = True
        except sqlite3.DatabaseError as exc:
            raise ValueError("Database validation failed.") from exc
        if version < 1 or version > _SCHEMA_VERSION:
            raise ValueError(f"Unsupported database schema version: {version}.")
        if integrity != ["ok"] or foreign_keys or not fts_ok:
            raise ValueError("Database failed integrity, foreign-key, or full-text validation.")
        return {"schema_version": version, "integrity_ok": True, "fts_ok": True}

    @staticmethod
    def _sha256_file(path: Path) -> str:
        digest = hashlib.sha256()
        with path.open("rb") as source:
            for chunk in iter(lambda: source.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()

    @classmethod
    def prune_backups(
        cls,
        directory: str | os.PathLike[str],
        *,
        retention_days: int,
    ) -> dict[str, Any]:
        """Remove only expired, hash-verified ContinuVault backups in one directory."""
        if not isinstance(retention_days, int) or not 1 <= retention_days <= 3650:
            raise ValueError("retention_days must be between 1 and 3650.")
        folder = Path(directory).expanduser().resolve()
        cutoff = datetime.now(UTC) - timedelta(days=retention_days)
        deleted: list[str] = []
        skipped = 0
        if folder.exists():
            for backup in folder.glob("continuvault-backup-*.sqlite3"):
                manifest_path = Path(f"{backup}.json")
                if (
                    backup.is_symlink()
                    or not backup.is_file()
                    or manifest_path.is_symlink()
                    or not manifest_path.is_file()
                ):
                    skipped += 1
                    continue
                try:
                    if manifest_path.stat().st_size > 16_384:
                        skipped += 1
                        continue
                    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                    created_at = datetime.fromisoformat(manifest["created_at"])
                    if created_at.tzinfo is None:
                        created_at = created_at.replace(tzinfo=UTC)
                    valid = (
                        isinstance(manifest, dict)
                        and manifest.get("format") == "continuvault.backup.v1"
                        and manifest.get("backup_name") == backup.name
                        and manifest.get("verified") is True
                        and manifest.get("integrity_ok") is True
                        and manifest.get("fts_ok") is True
                        and isinstance(manifest.get("sha256"), str)
                        and created_at < cutoff
                    )
                except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError):
                    skipped += 1
                    continue
                if not valid or cls._sha256_file(backup) != manifest["sha256"]:
                    skipped += 1
                    continue
                backup.unlink()
                manifest_path.unlink()
                deleted.append(str(backup))
        return {
            "directory": str(folder),
            "retention_days": retention_days,
            "deleted_count": len(deleted),
            "deleted": deleted,
            "skipped_count": skipped,
        }

    def backup_to(self, destination: str | os.PathLike[str]) -> dict[str, Any]:
        """Create a non-overwriting WAL-safe SQLite backup and a verified manifest."""
        target = Path(destination).expanduser().resolve()
        if target == self.path:
            raise ValueError("Backup destination must differ from the active database.")
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        descriptor = os.open(target, os.O_CREAT | os.O_EXCL | os.O_RDWR, 0o600)
        os.close(descriptor)
        manifest_path = Path(f"{target}.json")
        manifest_created = False
        try:
            backup = sqlite3.connect(target, timeout=5.0)
            try:
                with self._lock:
                    self._connection.backup(backup)
                validation = self._validate_connection(backup)
            finally:
                backup.close()
            digest = self._sha256_file(target)
            created_at = _utc_now()
            manifest = {
                "format": "continuvault.backup.v1",
                "backup_name": target.name,
                "created_at": created_at,
                "sha256": digest,
                "verified": True,
                **validation,
            }
            manifest_descriptor = os.open(
                manifest_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600
            )
            manifest_created = True
            with os.fdopen(manifest_descriptor, "w", encoding="utf-8") as output:
                json.dump(manifest, output, ensure_ascii=False, sort_keys=True, indent=2)
                output.write("\n")
                output.flush()
                os.fsync(output.fileno())
            return {
                "path": str(target),
                "manifest_path": str(manifest_path),
                "sha256": digest,
                "verified": True,
                **validation,
            }
        except BaseException:
            if manifest_created:
                manifest_path.unlink(missing_ok=True)
            target.unlink(missing_ok=True)
            Path(f"{target}-wal").unlink(missing_ok=True)
            Path(f"{target}-shm").unlink(missing_ok=True)
            raise

    @classmethod
    def restore_from(
        cls,
        source: str | os.PathLike[str],
        destination: str | os.PathLike[str],
        *,
        overwrite: bool = False,
    ) -> Path:
        """Validate a backup then restore atomically; overwrite requires explicit opt-in."""
        source_path = Path(source).expanduser().resolve(strict=True)
        target = Path(destination).expanduser().resolve()
        if source_path == target:
            raise ValueError("Restore source and destination must differ.")
        sidecars = (Path(f"{target}-wal"), Path(f"{target}-shm"))
        if any(sidecar.exists() for sidecar in sidecars):
            raise ValueError(
                "Restore refused because target SQLite sidecar files exist; stop users and "
                "resolve them before restoring."
            )
        if target.exists() and not overwrite:
            raise FileExistsError(target)
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        descriptor, temporary_name = tempfile.mkstemp(
            prefix=".continuvault-restore-", dir=target.parent
        )
        os.close(descriptor)
        temporary = Path(temporary_name)
        source_connection: sqlite3.Connection | None = None
        destination_connection: sqlite3.Connection | None = None
        try:
            manifest_path = Path(f"{source_path}.json")
            if manifest_path.exists() or manifest_path.is_symlink():
                if manifest_path.is_symlink() or not manifest_path.is_file():
                    raise ValueError("Backup manifest is not a regular file.")
                if manifest_path.stat().st_size > 16_384:
                    raise ValueError("Backup manifest exceeds the size limit.")
                try:
                    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
                    raise ValueError("Backup manifest is unreadable.") from exc
                if (
                    not isinstance(manifest, dict)
                    or manifest.get("format") != "continuvault.backup.v1"
                    or manifest.get("backup_name") != source_path.name
                    or manifest.get("verified") is not True
                    or manifest.get("integrity_ok") is not True
                    or manifest.get("fts_ok") is not True
                    or manifest.get("sha256") != cls._sha256_file(source_path)
                ):
                    raise ValueError("Backup manifest does not verify the source file.")
            source_connection = sqlite3.connect(
                f"{source_path.as_uri()}?mode=ro", uri=True, timeout=5.0
            )
            cls._validate_connection(source_connection, check_fts_integrity=False)
            destination_connection = sqlite3.connect(temporary, timeout=5.0)
            source_connection.backup(destination_connection)
            cls._validate_connection(destination_connection)
            destination_connection.close()
            destination_connection = None
            source_connection.close()
            source_connection = None
            os.chmod(temporary, 0o600)
            if overwrite:
                os.replace(temporary, target)
            else:
                os.link(temporary, target)
                temporary.unlink()
            return target
        except BaseException:
            if destination_connection is not None:
                destination_connection.close()
            if source_connection is not None:
                source_connection.close()
            temporary.unlink(missing_ok=True)
            raise

    def search(self, query: str, *, limit: int = 10, status: str = "active") -> list[Memory]:
        """Search indexed text safely; search terms are quoted as FTS literals."""
        if not isinstance(query, str) or not query.strip():
            raise ValueError("Search query must be a non-empty string.")
        if not 1 <= limit <= 100:
            raise ValueError("limit must be between 1 and 100.")
        if status not in {"active", "superseded", "deprecated", "all"}:
            raise ValueError("status must be active, superseded, deprecated, or all.")
        terms = re.findall(r"[\w]+", query, flags=re.UNICODE)
        if not terms:
            return []
        match_query = " AND ".join(f'"{term.replace(chr(34), chr(34) * 2)}"' for term in terms)
        status_clause = "" if status == "all" else "AND m.status = ?"
        parameters: list[Any] = [match_query]
        if status != "all":
            parameters.append(status)
        parameters.append(limit)
        with self._lock:
            rows = self._connection.execute(
                f"""
                SELECT m.*
                FROM memory_fts f
                JOIN memories m ON m.row_id = f.rowid
                WHERE memory_fts MATCH ? {status_clause}
                ORDER BY bm25(memory_fts), m.created_at DESC
                LIMIT ?
                """,
                parameters,
            ).fetchall()
        return [self._row_to_memory(row) for row in rows]

    def stats(self) -> dict[str, int]:
        with self._lock:
            rows = self._connection.execute(
                "SELECT status, COUNT(*) AS count FROM memories GROUP BY status"
            ).fetchall()
        counts = {row["status"]: int(row["count"]) for row in rows}
        return {
            "memories": sum(counts.values()),
            "active": counts.get("active", 0),
            "superseded": counts.get("superseded", 0),
            "deprecated": counts.get("deprecated", 0),
        }

    @classmethod
    def inspect_database(cls, database: str | os.PathLike[str]) -> dict[str, Any]:
        """Inspect an existing database without creating, migrating, or mutating it."""
        path = Path(database).expanduser().resolve(strict=True)
        connection = sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True, timeout=5.0)
        connection.row_factory = sqlite3.Row
        try:
            report = cls._validate_connection(connection, check_fts_integrity=False)
            rows = connection.execute(
                "SELECT status, COUNT(*) AS count FROM memories GROUP BY status"
            ).fetchall()
            counts = {row["status"]: int(row["count"]) for row in rows}
            report.update(
                {
                    "database": str(path),
                    "stats": {
                        "memories": sum(counts.values()),
                        "active": counts.get("active", 0),
                        "superseded": counts.get("superseded", 0),
                        "deprecated": counts.get("deprecated", 0),
                    },
                }
            )
            return report
        finally:
            connection.close()

    def health_check(self) -> dict[str, Any]:
        """Run read-only SQLite, foreign-key, and FTS row-count checks."""
        with self._lock:
            return self._validate_connection(self._connection, check_fts_integrity=False)

    def integrity_check(self) -> list[str]:
        with self._lock:
            rows = self._connection.execute("PRAGMA integrity_check").fetchall()
        return [str(row[0]) for row in rows]

    def close(self) -> None:
        with self._lock:
            self._connection.close()

    def __enter__(self) -> MemoryStore:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
