import os
import stat

import pytest

from continuvault.knowledge import ReviewedKnowledgeStore


def test_only_explicitly_reviewed_markdown_is_retrievable(tmp_path):
    store = ReviewedKnowledgeStore(tmp_path / "knowledge")
    draft = store.create(
        "recovery-policy",
        "Recovery policy",
        "Synthetic note on restore verification.",
        source="synthetic-test",
    )

    assert draft.status == "draft"
    assert store.list_reviewed() == []
    with pytest.raises(KeyError, match="not reviewed"):
        store.get_reviewed("recovery-policy")

    reviewed = store.approve(
        "recovery-policy",
        reviewer="Synthetic reviewer",
        evidence="Checked against synthetic acceptance criteria.",
        tags=["recovery", "operations"],
    )
    assert reviewed.status == "reviewed"
    assert reviewed.content == "Synthetic note on restore verification."
    assert len(store.list_reviewed()) == 1
    assert stat.S_IMODE(os.stat(reviewed.path).st_mode) == 0o600


def test_reviewed_markdown_cannot_change_without_reapproval(tmp_path):
    store = ReviewedKnowledgeStore(tmp_path / "knowledge")
    store.create("safe-restore", "Safe restore", "Original reviewed text.", source="test")
    article = store.approve(
        "safe-restore",
        reviewer="Synthetic reviewer",
        evidence="Checked synthetic restore steps.",
    )
    article.path.write_text(
        article.path.read_text(encoding="utf-8").replace(
            "Original reviewed text.", "Unreviewed replacement text."
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="changed since review"):
        store.get_reviewed("safe-restore")


def test_knowledge_slugs_cannot_escape_store_directory(tmp_path):
    store = ReviewedKnowledgeStore(tmp_path / "knowledge")
    with pytest.raises(ValueError, match="slug"):
        store.create("../outside", "Unsafe", "No content.", source="test")
    assert list(tmp_path.iterdir()) == [tmp_path / "knowledge"]


def test_knowledge_draft_rejects_credential_shaped_text(tmp_path):
    store = ReviewedKnowledgeStore(tmp_path / "knowledge")
    with pytest.raises(ValueError, match="credential pattern"):
        store.create(
            "credential-note",
            "Credential note",
            "API_KEY=synthetic-placeholder-value",
            source="test",
        )
    assert list(store.root.glob("*.md")) == []


def test_knowledge_reset_requires_explicit_confirmation(tmp_path):
    store = ReviewedKnowledgeStore(tmp_path / "knowledge")
    store.create("draft-note", "Draft", "Synthetic content.", source="test")

    with pytest.raises(ValueError, match="confirm"):
        store.reset_all()
    assert len(list(store.root.glob("*.md"))) == 1

    assert store.reset_all(confirm=True) == 1
    assert list(store.root.glob("*.md")) == []
