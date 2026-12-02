from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILDER = ROOT / "scripts" / "build_hermes_plugin.py"


def test_builder_creates_profile_plugin_with_vendored_core(tmp_path: Path) -> None:
    destination = tmp_path / "continuvault"
    result = subprocess.run(
        [sys.executable, str(BUILDER), "--output", str(destination)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert (destination / "__init__.py").is_file()
    assert (destination / "plugin.yaml").is_file()
    assert (destination / "config_schema.py").is_file()
    assert (destination / "vendor" / "continuvault" / "storage.py").is_file()
    assert (destination / "vendor" / "continuvault" / "hermes_provider.py").is_file()
    assert "register_memory_provider" in (destination / "__init__.py").read_text()
    assert (
        "from continuvault.hermes_provider import register"
        in (destination / "__init__.py").read_text()
    )
    assert (
        "register_memory_provider"
        in (destination / "vendor" / "continuvault" / "hermes_provider.py").read_text()
    )
    assert "Remember:" in (destination / "README.md").read_text()
    assert not list(destination.rglob("*.sqlite3"))
    assert not list(destination.rglob(".env"))


def test_builder_refuses_to_replace_existing_directory(tmp_path: Path) -> None:
    destination = tmp_path / "existing"
    destination.mkdir()
    sentinel = destination / "keep.txt"
    sentinel.write_text("preserve", encoding="utf-8")

    result = subprocess.run(
        [sys.executable, str(BUILDER), "--output", str(destination)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode != 0
    assert sentinel.read_text(encoding="utf-8") == "preserve"
