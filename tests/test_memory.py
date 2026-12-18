from javed_ai.memory import MemoryStore


def test_memory_keeps_only_recent_messages():
    memory = MemoryStore(max_messages=2)
    memory.append("s1", "user", "one")
    memory.append("s1", "assistant", "two")
    memory.append("s1", "user", "three")
    assert memory.get("s1") == [
        {"role": "assistant", "content": "two"},
        {"role": "user", "content": "three"},
    ]


def test_sqlite_memory_persists_and_clears(tmp_path):
    path = str(tmp_path / "memory.sqlite3")
    first = MemoryStore(path)
    first.append("s1", "user", "hello")
    second = MemoryStore(path)
    assert second.get("s1") == [{"role": "user", "content": "hello"}]
    second.clear("s1")
    assert first.get("s1") == []
