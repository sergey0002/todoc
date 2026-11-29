"""Stage 6 — storage ports: fake adapters and real/fake contract parity."""

from __future__ import annotations

from pathlib import Path

from todoc.adapters.history.store import FileHistoryStore
from todoc.application.registry import JsonParseCache, RegistryStore
from todoc.application.storage import SnapshotQuery
from todoc.testing.fakes import FakeHistoryStore, FakeIndexStore, FakeParseCache


def test_fake_index_store_roundtrip() -> None:
    store = FakeIndexStore()
    assert store.load_current() is None
    assert store.inspect("d").state == "missing"
    gen_id = store.publish(
        {"dataset_id": "d"}, [], [], [], [], [], digest="sha256:corpus",
    )
    assert store.load_current() is not None
    assert store.inspect("d", "sha256:corpus").state == "valid"
    assert store.inspect("d", "sha256:other").state == "stale"
    query = SnapshotQuery("d", gen_id, ("folders", "documents"))
    assert store.read_snapshot(query) is not None
    assert store.read_current_meta()["dataset_id"] == "d"
    assert store.current_generation_id() == gen_id
    assert store.config_digest().startswith("sha256:")
    assert store.require_current()["dataset"]["dataset_id"] == "d"
    store.write_stats([type("F", (), {"size": 5})(), type("F", (), {"size": 7})()])
    assert store.read_stats()["files"]["count"] == 2


def test_fake_index_store_require_current_raises_when_empty() -> None:
    store = FakeIndexStore()
    import pytest

    with pytest.raises(RuntimeError):
        store.require_current()


def test_fake_parse_cache_roundtrip() -> None:
    cache = FakeParseCache()
    assert cache.read("a.md", "sha256:x") is None
    assert cache.invalidate("a.md") is False
    cache.write("a.md", "sha256:x", {"tokens": [1, 2]})
    assert cache.read("a.md", "sha256:x") == {"tokens": [1, 2]}
    assert cache.read("a.md", "sha256:y") is None
    assert cache.invalidate("a.md") is True
    assert cache.read("a.md", "sha256:x") is None


def test_fake_history_store_roundtrip() -> None:
    store = FakeHistoryStore()
    assert store.read_events() == []
    assert store.read_refs() == {}
    with store.transaction():
        event_id = store.append_event({"op": "create", "path": "a.md"})
    assert event_id == "0"
    assert store.read_events()[0]["op"] == "create"
    assert store.event_bytes({"a": 1}) > 0
    store.write_refs({"head": "rev1"})
    assert store.read_refs() == {"head": "rev1"}
    digest = store.write_snapshot(b"content")
    assert store.list_snapshots() == [digest]
    assert store.read_snapshot(digest) == b"content"
    assert store.remove_snapshot(digest) is True
    assert store.remove_snapshot(digest) is False
    store.replace_events([{"op": "x"}])
    assert store.read_events() == [{"op": "x"}]
    assert store.check_backup_destination(Path("/tmp")) is None
    assert store.backup_manifest() == {}
    assert store.write_backup(Path("/tmp"), {}) == 0
    assert list(store.events_iter()) == [{"op": "x"}]


def test_parse_cache_real_fake_parity(tmp_path: Path) -> None:
    payload = {"tokens": [1, 2, 3]}
    real = JsonParseCache(tmp_path)
    fake = FakeParseCache()
    for cache in (real, fake):
        assert cache.read("doc.md", "sha256:abc") is None
        cache.write("doc.md", "sha256:abc", payload)
        assert cache.read("doc.md", "sha256:abc") == payload
        assert cache.invalidate("doc.md") is True
        assert cache.read("doc.md", "sha256:abc") is None


def test_history_store_real_fake_parity(tmp_path: Path) -> None:
    event = {"op": "create", "path": "a.md", "before": None, "after": "sha256:abc"}
    real = FileHistoryStore(tmp_path)
    fake = FakeHistoryStore()
    real_id = real.append_event(event)
    fake_id = fake.append_event(event)
    # Both publish one event and return a stable id.
    assert real.read_events()[0]["op"] == "create"
    assert fake.read_events()[0]["op"] == "create"
    assert isinstance(real_id, str) and isinstance(fake_id, str)
    # Both can list snapshots (real may be empty until a snapshot is written).
    assert isinstance(real.list_snapshots(), list)
    assert isinstance(fake.list_snapshots(), list)


def test_index_store_real_fake_parity(tmp_path: Path) -> None:
    real = RegistryStore(tmp_path)
    fake = FakeIndexStore()
    dataset = {"dataset_id": "d"}
    corpus = "sha256:corpus"
    real_id = real.publish(dataset, [], [], [], [], [], digest=corpus)
    fake_id = fake.publish(dataset, [], [], [], [], [], digest=corpus)
    # Both return a generation id and expose a current index afterwards.
    assert isinstance(real_id, str) and real_id
    assert isinstance(fake_id, str) and fake_id
    assert real.load_current() is not None
    assert fake.load_current() is not None
    assert real.inspect("d", corpus).state == "valid"
    assert fake.inspect("d", corpus).state == "valid"
    assert real.inspect("d", "sha256:other").state == "stale"
    assert fake.inspect("d", "sha256:other").state == "stale"
