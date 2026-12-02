import pytest

from continuvault.storage import MemoryStore


def test_project_tasks_and_verified_checkpoints_persist(tmp_path):
    database = tmp_path / "memory.sqlite3"
    with MemoryStore(database) as store:
        project = store.create_project(
            "Fictional inventory migration",
            summary="Synthetic continuity example.",
        )
        task = store.create_task(project.project_id, "Validate the sample export")
        updated = store.update_task(task.task_id, status="completed")
        checkpoint = store.add_checkpoint(
            project.project_id,
            "Export validation passed",
            evidence="Synthetic test suite result",
            verified=True,
        )

        assert updated.status == "completed"
        assert updated.project_id == project.project_id
        assert checkpoint.verified is True

    with MemoryStore(database) as reopened:
        assert reopened.get_project(project.project_id).name == "Fictional inventory migration"
        assert reopened.list_tasks(project.project_id)[0].status == "completed"
        assert reopened.list_checkpoints(project.project_id)[0].evidence == (
            "Synthetic test suite result"
        )


def test_task_creation_rejects_missing_project(tmp_path):
    with MemoryStore(tmp_path / "memory.sqlite3") as store:
        with pytest.raises(KeyError, match="Project not found"):
            store.create_task("missing-project", "Synthetic task")


def test_error_history_distinguishes_attempted_from_verified_solutions(tmp_path):
    with MemoryStore(tmp_path / "memory.sqlite3") as store:
        error = store.record_error(
            "Synthetic search failure",
            details="A fictional index lookup returned no rows.",
            source="test",
        )
        attempted = store.record_solution(
            error.error_id,
            "Rebuild the local search index.",
            status="attempted",
        )
        assert attempted.status == "attempted"
        verified = store.verify_solution(
            attempted.solution_id,
            evidence="A synthetic regression test passed.",
        )
        assert verified.status == "verified"
        assert verified.evidence == "A synthetic regression test passed."
        assert store.list_solutions(error.error_id)[0].status == "verified"


def test_maintenance_reports_duplicates_without_deleting_memories(tmp_path):
    with MemoryStore(tmp_path / "memory.sqlite3") as store:
        first = store.add_memory(
            "Synthetic reminder: preserve the demo export.",
            category="test",
            source="test",
        )
        second = store.add_memory(
            "Synthetic   reminder: preserve the demo export.",
            category="test",
            source="test",
        )

        report = store.run_maintenance()

        assert report.integrity_ok is True
        assert sorted([first.memory_id, second.memory_id]) in report.duplicate_groups
        assert store.stats()["active"] == 2


def test_last_verified_checkpoint_ignores_newer_unverified_checkpoint(tmp_path):
    with MemoryStore(tmp_path / "memory.sqlite3") as store:
        project = store.create_project("Synthetic checkpoint ordering")
        verified = store.add_checkpoint(
            project.project_id,
            "Verified baseline",
            evidence="Synthetic acceptance evidence",
            verified=True,
        )
        store.add_checkpoint(
            project.project_id,
            "Unverified later observation",
            evidence="Not yet checked",
            verified=False,
        )

        assert store.last_verified_checkpoint(project.project_id) == verified


def test_solution_events_preserve_insertion_order_for_equal_timestamps(tmp_path):
    with MemoryStore(tmp_path / "memory.sqlite3") as store:
        error = store.record_error("Synthetic event ordering failure", source="test")
        solution = store.record_solution(error.error_id, "Synthetic attempt")
        store.verify_solution(solution.solution_id, evidence="Synthetic verification")

        # Force a timestamp tie and IDs whose lexical order is opposite to insertion order.
        with store._connection:
            store._connection.execute(
                "UPDATE solution_events SET created_at = ? WHERE solution_id = ?",
                ("2026-01-01T00:00:00+00:00", solution.solution_id),
            )
            store._connection.execute(
                "UPDATE solution_events SET event_id = ? WHERE solution_id = ? AND event_type = ?",
                ("z-attempted", solution.solution_id, "attempted"),
            )
            store._connection.execute(
                "UPDATE solution_events SET event_id = ? WHERE solution_id = ? AND event_type = ?",
                ("a-verified", solution.solution_id, "verified"),
            )

        events = store.list_solution_events(solution.solution_id)
        assert [event["event_type"] for event in events] == ["attempted", "verified"]


def test_verified_checkpoint_requires_evidence(tmp_path):
    with MemoryStore(tmp_path / "memory.sqlite3") as store:
        project = store.create_project("Synthetic evidence gate")
        with pytest.raises(ValueError, match="evidence"):
            store.add_checkpoint(
                project.project_id,
                "A claim without proof",
                verified=True,
            )
