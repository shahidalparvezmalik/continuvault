import json
import os
import stat

import pytest

from continuvault.storage import MemoryStore


def test_backup_restore_preserves_memory_and_operational_records(tmp_path):
    source_database = tmp_path / "source.sqlite3"
    backup_path = tmp_path / "backups" / "snapshot.sqlite3"
    restored_database = tmp_path / "restored.sqlite3"

    with MemoryStore(source_database) as store:
        store.add_memory(
            "Synthetic recovery marker for project continuity.",
            category="test",
            source="backup-test",
            trust="user_confirmed",
        )
        project = store.create_project("Synthetic recovery project")
        task = store.create_task(project.project_id, "Verify restored task")
        store.add_checkpoint(
            project.project_id,
            "Backup source verified",
            evidence="Synthetic test fixture",
            verified=True,
        )
        report = store.backup_to(backup_path)

    assert report["verified"] is True
    assert stat.S_IMODE(os.stat(backup_path).st_mode) == 0o600

    MemoryStore.restore_from(backup_path, restored_database)
    with MemoryStore(restored_database) as restored:
        assert len(restored.search("synthetic recovery marker")) == 1
        assert restored.list_tasks(project.project_id)[0].task_id == task.task_id
        assert restored.last_verified_checkpoint(project.project_id).title == (
            "Backup source verified"
        )


def test_restore_refuses_to_overwrite_without_explicit_permission(tmp_path):
    source = tmp_path / "source.sqlite3"
    backup = tmp_path / "snapshot.sqlite3"
    destination = tmp_path / "existing.sqlite3"
    with MemoryStore(source) as store:
        store.backup_to(backup)
    destination.write_text("preserve me", encoding="utf-8")

    with pytest.raises(FileExistsError):
        MemoryStore.restore_from(backup, destination)
    assert destination.read_text(encoding="utf-8") == "preserve me"


def test_restore_refuses_stale_wal_sidecars_even_with_overwrite(tmp_path):
    source = tmp_path / "source.sqlite3"
    backup = tmp_path / "snapshot.sqlite3"
    destination = tmp_path / "existing.sqlite3"
    with MemoryStore(source) as store:
        store.backup_to(backup)
    destination.write_text("preserve me", encoding="utf-8")
    wal = tmp_path / "existing.sqlite3-wal"
    wal.write_text("stale sidecar", encoding="utf-8")

    with pytest.raises(ValueError, match="sidecar"):
        MemoryStore.restore_from(backup, destination, overwrite=True)
    assert destination.read_text(encoding="utf-8") == "preserve me"
    assert wal.read_text(encoding="utf-8") == "stale sidecar"


def test_backup_retention_removes_only_expired_verified_backups(tmp_path):
    directory = tmp_path / "backups"
    directory.mkdir()
    with MemoryStore(tmp_path / "source.sqlite3") as store:
        old_backup = directory / "continuvault-backup-old.sqlite3"
        current_backup = directory / "continuvault-backup-current.sqlite3"
        unrelated = directory / "user-data.sqlite3"
        old_report = store.backup_to(old_backup)
        store.backup_to(current_backup)
        store.backup_to(unrelated)

    manifest_path = old_backup.with_suffix(old_backup.suffix + ".json")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["created_at"] = "2000-01-01T00:00:00+00:00"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    report = MemoryStore.prune_backups(directory, retention_days=30)
    assert report["deleted_count"] == 1
    assert not old_backup.exists()
    assert not manifest_path.exists()
    assert current_backup.exists()
    assert unrelated.exists()
    assert old_report["verified"] is True
