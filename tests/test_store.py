from concurrent.futures import ThreadPoolExecutor

from continuvault.storage import MemoryStore


def test_new_database_starts_empty_and_passes_integrity(tmp_path):
    store = MemoryStore(tmp_path / "memory.sqlite3")
    try:
        assert store.stats()["memories"] == 0
        assert store.integrity_check() == ["ok"]
    finally:
        store.close()


def test_separate_store_instances_support_concurrent_writes(tmp_path):
    database = tmp_path / "concurrent.sqlite3"
    stores = [MemoryStore(database), MemoryStore(database)]
    try:

        def add(index: int) -> str:
            store = stores[index % len(stores)]
            return store.add_memory(f"Synthetic concurrent record {index}").memory_id

        with ThreadPoolExecutor(max_workers=8) as executor:
            memory_ids = list(executor.map(add, range(60)))
        assert len(set(memory_ids)) == 60
    finally:
        for store in stores:
            store.close()

    with MemoryStore(database) as reopened:
        assert reopened.stats()["memories"] == 60
        assert len(reopened.search("Synthetic concurrent record", limit=100)) == 60
        assert reopened.integrity_check() == ["ok"]


def test_memory_persists_and_is_searchable_after_reopen(tmp_path):
    database = tmp_path / "memory.sqlite3"
    store = MemoryStore(database)
    created = store.add_memory(
        "Use synthetic records for every test.",
        category="instruction",
        source="user",
        trust="user_confirmed",
    )
    memory_id = created.memory_id
    store.close()

    reopened = MemoryStore(database)
    try:
        matches = reopened.search("synthetic records")
        assert [item.memory_id for item in matches] == [memory_id]
        assert matches[0].trust == "user_confirmed"
    finally:
        reopened.close()


def test_correction_supersedes_but_preserves_the_original(tmp_path):
    store = MemoryStore(tmp_path / "memory.sqlite3")
    try:
        original = store.add_memory(
            "The old instruction is to retain drafts.",
            category="instruction",
            source="user",
            trust="unverified",
        )
        corrected = store.correct_memory(
            original.memory_id,
            "The current instruction is to archive drafts.",
            source="user",
            trust="user_confirmed",
        )

        assert corrected.status == "active"
        assert corrected.supersedes_id == original.memory_id
        assert store.get_memory(original.memory_id).status == "superseded"
        assert [m.memory_id for m in store.search("retain drafts", status="all")] == [
            original.memory_id
        ]
        assert [m.memory_id for m in store.search("archive drafts")] == [corrected.memory_id]
    finally:
        store.close()


def test_memory_relationships_are_directional_and_persist(tmp_path):
    database = tmp_path / "memory.sqlite3"
    with MemoryStore(database) as store:
        source = store.add_memory("A fictional project decision.", category="decision")
        target = store.add_memory("A synthetic supporting record.", category="fact")
        link = store.link_memories(source.memory_id, target.memory_id, "supports")
        assert link.source_id == source.memory_id
        assert link.target_id == target.memory_id
        assert link.relation == "supports"

    with MemoryStore(database) as reopened:
        links = reopened.relationships_for(source.memory_id)
        assert [(item.target_id, item.relation) for item in links] == [
            (target.memory_id, "supports")
        ]
