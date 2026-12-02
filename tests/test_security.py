import os
import stat

import pytest

from continuvault.storage import MemoryStore


@pytest.mark.skipif(os.name != "posix", reason="POSIX file mode semantics")
def test_new_database_file_is_created_with_owner_only_permissions(tmp_path):
    database = tmp_path / "private" / "continuvault.sqlite3"
    store = MemoryStore(database)
    try:
        assert stat.S_IMODE(database.stat().st_mode) == 0o600
    finally:
        store.close()


def test_possible_credentials_are_rejected_before_memory_is_stored(tmp_path):
    store = MemoryStore(tmp_path / "security.sqlite3")
    try:
        with pytest.raises(ValueError, match="credential pattern"):
            store.add_memory("API_KEY=synthetic-placeholder-value")
        assert store.stats()["memories"] == 0
    finally:
        store.close()


def test_credential_detector_does_not_block_benign_mentions(tmp_path):
    store = MemoryStore(tmp_path / "security.sqlite3")
    try:
        saved = store.add_memory("Document the access token rotation procedure.")
        assert saved.content == "Document the access token rotation procedure."
    finally:
        store.close()


def test_possible_credentials_in_memory_metadata_are_rejected(tmp_path):
    store = MemoryStore(tmp_path / "security.sqlite3")
    try:
        with pytest.raises(ValueError, match="credential pattern"):
            store.add_memory("Synthetic note", metadata={"credential": "password=synthetic"})
        assert store.stats()["memories"] == 0
    finally:
        store.close()


def test_possible_credentials_in_work_history_are_rejected(tmp_path):
    store = MemoryStore(tmp_path / "security.sqlite3")
    try:
        with pytest.raises(ValueError, match="credential pattern"):
            store.record_work_event("note", "API_KEY=synthetic-placeholder-value")
        assert store.work_history() == []
    finally:
        store.close()


def test_possible_credentials_in_project_task_and_checkpoint_are_rejected(tmp_path):
    store = MemoryStore(tmp_path / "security.sqlite3")
    try:
        with pytest.raises(ValueError, match="credential pattern"):
            store.create_project("Synthetic project", summary="password=synthetic")
        project = store.create_project("Synthetic project")

        with pytest.raises(ValueError, match="credential pattern"):
            store.create_task(project.project_id, "Synthetic task", details="password=synthetic")
        assert store.list_tasks(project.project_id) == []

        with pytest.raises(ValueError, match="credential pattern"):
            store.add_checkpoint(
                project.project_id,
                "Synthetic checkpoint",
                details="safe",
                evidence="API_KEY=synthetic-placeholder-value",
                verified=True,
            )
        assert store.list_checkpoints(project.project_id) == []
    finally:
        store.close()


def test_possible_credentials_in_error_and_solution_records_are_rejected(tmp_path):
    store = MemoryStore(tmp_path / "security.sqlite3")
    try:
        with pytest.raises(ValueError, match="credential pattern"):
            store.record_error("API_KEY=synthetic-placeholder-value", source="test")
        assert store.list_errors() == []

        error = store.record_error("Synthetic error", source="test")
        with pytest.raises(ValueError, match="credential pattern"):
            store.record_solution(error.error_id, "password=synthetic")
        assert store.list_solutions(error.error_id) == []

        solution = store.record_solution(error.error_id, "Synthetic attempted fix")
        with pytest.raises(ValueError, match="credential pattern"):
            store.verify_solution(
                solution.solution_id, evidence="API_KEY=synthetic-placeholder-value"
            )
        assert store.list_solutions(error.error_id)[0].status == "attempted"
    finally:
        store.close()
