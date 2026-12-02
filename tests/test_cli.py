import json

from continuvault.cli import main


def test_cli_init_add_search_and_status(tmp_path, capsys):
    database = tmp_path / "cli-memory.sqlite3"
    arguments = ["--database", str(database)]

    assert main([*arguments, "init"]) == 0
    initialized = json.loads(capsys.readouterr().out)
    assert initialized["initialized"] is True

    assert (
        main(
            [
                *arguments,
                "memory",
                "add",
                "Synthetic export retention preference",
                "--category",
                "test",
                "--source",
                "cli-test",
            ]
        )
        == 0
    )
    added = json.loads(capsys.readouterr().out)
    assert added["category"] == "test"

    assert main([*arguments, "memory", "search", "export retention"]) == 0
    results = json.loads(capsys.readouterr().out)
    assert len(results) == 1
    assert results[0]["memory_id"] == added["memory_id"]

    assert main([*arguments, "status"]) == 0
    status = json.loads(capsys.readouterr().out)
    assert status["stats"]["active"] == 1


def test_status_does_not_create_a_missing_database(tmp_path, capsys):
    database = tmp_path / "must-remain-missing.sqlite3"
    assert main(["--database", str(database), "status"]) == 1
    report = json.loads(capsys.readouterr().out)
    assert report["error"]
    assert not database.exists()


def test_cli_backup_destination_directory_creates_timestamped_verified_file(tmp_path, capsys):
    database = tmp_path / "source.sqlite3"
    destination_dir = tmp_path / "backups"
    assert main(["--database", str(database), "init"]) == 0
    capsys.readouterr()

    assert (
        main(
            [
                "--database",
                str(database),
                "backup",
                "--destination-dir",
                str(destination_dir),
                "--retention-days",
                "30",
            ]
        )
        == 0
    )
    report = json.loads(capsys.readouterr().out)
    assert report["verified"] is True
    assert report["path"].startswith(str(destination_dir / "continuvault-backup-"))


def test_cli_backup_restore_and_explicit_reset(tmp_path, capsys):
    database = tmp_path / "source.sqlite3"
    backup = tmp_path / "backups" / "snapshot.sqlite3"
    restored = tmp_path / "restored.sqlite3"
    root_args = ["--database", str(database)]
    assert main([*root_args, "init"]) == 0
    capsys.readouterr()
    assert main([*root_args, "memory", "add", "Synthetic backup marker"]) == 0
    capsys.readouterr()

    assert main([*root_args, "backup", "--destination", str(backup)]) == 0
    backup_report = json.loads(capsys.readouterr().out)
    assert backup_report["verified"] is True

    assert main(["--database", str(restored), "restore", "--source", str(backup)]) == 0
    restore_report = json.loads(capsys.readouterr().out)
    assert restore_report["restored"] is True

    assert main(["--database", str(restored), "status"]) == 0
    status = json.loads(capsys.readouterr().out)
    assert status["stats"]["active"] == 1

    assert (
        main(
            [
                "--database",
                str(restored),
                "knowledge",
                "add",
                "restore-guide",
                "Restore guide",
                "Synthetic recovery note",
                "--source",
                "cli-test",
            ]
        )
        == 0
    )
    capsys.readouterr()

    assert main(["--database", str(restored), "reset", "--confirm", "RESET ALL MEMORY"]) == 0
    reset_report = json.loads(capsys.readouterr().out)
    assert reset_report["memories"] == 1
    assert reset_report["reviewed_knowledge_files"] == 1
    assert main(["--database", str(restored), "status"]) == 0
    assert json.loads(capsys.readouterr().out)["stats"]["memories"] == 0
