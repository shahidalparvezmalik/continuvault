import pytest

from continuvault.storage import MemoryStore


def test_selective_delete_requires_explicit_confirmation(tmp_path):
    with MemoryStore(tmp_path / "memory.sqlite3") as store:
        record = store.add_memory(
            "Synthetic record selected for deletion.",
            category="test",
            source="delete-test",
        )

        with pytest.raises(ValueError, match="confirm"):
            store.delete_memory(record.memory_id)
        assert store.get_memory(record.memory_id).content == (
            "Synthetic record selected for deletion."
        )

        assert store.delete_memory(record.memory_id, confirm=True) is True
        with pytest.raises(KeyError, match="Memory not found"):
            store.get_memory(record.memory_id)


def test_memory_reset_requires_explicit_confirmation(tmp_path):
    with MemoryStore(tmp_path / "memory.sqlite3") as store:
        store.add_memory("Synthetic reset fixture.", category="test", source="test")
        project = store.create_project("Synthetic reset project")
        store.create_task(project.project_id, "Synthetic pending item")
        store.record_work_event(
            "task_update", "Synthetic work-history item", project_id=project.project_id
        )

        with pytest.raises(ValueError, match="confirm"):
            store.reset_all()
        assert store.stats()["memories"] == 1

        store.reset_all(confirm=True)
        assert store.stats()["memories"] == 0
        assert store.work_history() == []
        with pytest.raises(KeyError, match="Project not found"):
            store.get_project(project.project_id)


def test_export_import_preserves_history_links_and_downgrades_untrusted_source(tmp_path):
    export_path = tmp_path / "memory-export.json"
    with MemoryStore(tmp_path / "source.sqlite3") as source:
        original = source.add_memory(
            "Synthetic policy draft: retain the export for seven days.",
            category="instruction",
            source="synthetic-user-note",
            trust="user_confirmed",
        )
        corrected = source.correct_memory(
            original.memory_id,
            "Synthetic policy update: retain the export for fourteen days.",
            source="synthetic-user-correction",
            trust="user_confirmed",
        )
        supporting = source.add_memory(
            "Synthetic recovery note for the export.",
            category="fact",
            source="synthetic-test",
            trust="verified",
        )
        source.link_memories(corrected.memory_id, supporting.memory_id, "supported_by")
        export_report = source.export_memories(export_path, include_history=True)

    assert export_report["memory_count"] == 3

    with MemoryStore(tmp_path / "target.sqlite3") as target:
        import_report = target.import_memories(export_path)
        id_map = import_report["memory_id_map"]
        imported_original = target.get_memory(id_map[original.memory_id])
        imported_corrected = target.get_memory(id_map[corrected.memory_id])
        assert imported_original.trust == "untrusted"
        assert imported_original.status == "superseded"
        assert imported_corrected.supersedes_id == imported_original.memory_id
        assert (
            target.relationships_for(imported_corrected.memory_id)[0].target_id
            == id_map[supporting.memory_id]
        )
        assert any(
            receipt.operation == "corrected" and "-Synthetic policy draft" in receipt.diff
            for receipt in target.memory_change_receipts(imported_corrected.memory_id)
        )


def test_memory_corrections_record_a_diff_and_deletion_removes_its_receipt(tmp_path):
    with MemoryStore(tmp_path / "memory.sqlite3") as store:
        original = store.add_memory(
            "Synthetic value: retain for seven days.",
            category="policy",
            source="test",
        )
        corrected = store.correct_memory(
            original.memory_id,
            "Synthetic value: retain for fourteen days.",
        )

        receipts = store.memory_change_receipts(corrected.memory_id)
        correction = next(receipt for receipt in receipts if receipt.operation == "corrected")
        assert "-Synthetic value: retain for seven days." in correction.diff
        assert "+Synthetic value: retain for fourteen days." in correction.diff

        store.delete_memory(original.memory_id, confirm=True)
        assert store.memory_change_receipts(corrected.memory_id) == []


def test_daily_work_history_filters_by_date_and_project(tmp_path):
    with MemoryStore(tmp_path / "memory.sqlite3") as store:
        project = store.create_project("Synthetic daily history")
        task = store.create_task(project.project_id, "Record a daily event")
        store.record_work_event(
            "task_update",
            "Synthetic task moved forward",
            details="No production data used.",
            project_id=project.project_id,
            task_id=task.task_id,
            event_date="2026-11-30",
            source="synthetic-test",
        )
        store.record_work_event(
            "note",
            "Synthetic event from another day",
            event_date="2026-11-29",
            source="synthetic-test",
        )

        history = store.work_history(
            start_date="2026-11-30",
            end_date="2026-11-30",
            project_id=project.project_id,
        )
        assert len(history) == 1
        assert history[0].task_id == task.task_id


def test_schema_v5_migrates_to_v6_without_losing_memories(tmp_path):
    database = tmp_path / "legacy.sqlite3"
    with MemoryStore(database) as store:
        existing = store.add_memory(
            "Synthetic pre-migration state.",
            category="test",
            source="migration-test",
        )
        with store._connection:
            store._connection.execute("DROP INDEX memory_change_receipts_before_idx")
            store._connection.execute("DROP INDEX memory_change_receipts_after_idx")
            store._connection.execute("DROP TABLE memory_change_receipts")
            store._connection.execute("DROP INDEX work_history_date_created_idx")
            store._connection.execute("DROP INDEX work_history_project_date_idx")
            store._connection.execute("DROP TABLE work_history_events")
            store._connection.execute("PRAGMA user_version = 5")

    with MemoryStore(database) as migrated:
        assert migrated.schema_version == 6
        assert migrated.get_memory(existing.memory_id).content == ("Synthetic pre-migration state.")
        assert migrated.memory_change_receipts(existing.memory_id) == []
