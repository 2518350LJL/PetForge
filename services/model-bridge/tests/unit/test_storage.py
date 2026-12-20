from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest


def test_atomic_restart_and_interrupted_commit(isolated_data, monkeypatch):
    from petforge_bridge.storage.json_store import JsonStore

    store = JsonStore()
    assert store.path.parent == isolated_data
    state = {"waiting": {"version": 2, "name": "毛毛盾"}, "ore": 9}
    store.update(lambda _: state)
    assert JsonStore().read() == state
    original = Path.replace

    def stop(src, dst):
        if dst == store.path:
            raise OSError("simulated power loss")
        return original(src, dst)

    monkeypatch.setattr(Path, "replace", stop)
    with pytest.raises(OSError):
        store.update(lambda d: dict(d, ore=0))
    assert JsonStore().read() == state


def test_corruption_is_reported_preserved_and_recoverable(isolated_data):
    from petforge_bridge.storage.json_store import CorruptSave, JsonStore

    store = JsonStore()
    store.update(lambda _: {"claim": "once"})
    store.path.write_bytes(b"{half")
    with pytest.raises(CorruptSave):
        store.read()
    with pytest.raises(CorruptSave):
        store.update(lambda _: {})
    assert store.path.read_bytes() == b"{half"
    assert store.recover()["claim"] == "once"
    assert any(p.read_bytes() == b"{half" for p in isolated_data.glob("damaged-*.save"))
    assert JsonStore().read()["claim"] == "once"
    with pytest.raises(CorruptSave):
        store.recover()


def test_read_fails_closed_if_primary_missing_or_both_broken(isolated_data):
    from petforge_bridge.storage.json_store import CorruptSave, JsonStore

    store = JsonStore()
    store.update(lambda _: {"v": 3})
    store.path.unlink()
    with pytest.raises(CorruptSave):
        store.read()
    assert store.recover() == {"v": 3}
    store.path.write_bytes(b"[]")
    store.backup.write_bytes(b"[]")
    with pytest.raises(CorruptSave):
        store.recover()
    assert store.path.read_bytes() == b"[]"


def test_serialized_transactions_across_handles():
    from petforge_bridge.storage.json_store import JsonStore

    def gain(_):
        JsonStore().update(lambda d: {"coins": d.get("coins", 0) + 1})

    with ThreadPoolExecutor(5) as pool:
        list(pool.map(gain, range(15)))
    assert JsonStore().read() == {"coins": 15}


def test_failed_mirror_can_never_restore_an_older_reward(monkeypatch):
    from petforge_bridge.storage.json_store import CorruptSave, JsonStore

    store = JsonStore()
    store.update(lambda _: {"claimed": False})
    replace = Path.replace

    def no_mirror(src, dst):
        if dst == store.backup:
            raise OSError("disk full")
        return replace(src, dst)

    monkeypatch.setattr(Path, "replace", no_mirror)
    with pytest.warns(RuntimeWarning):
        store.update(lambda _: {"claimed": True})
    store.path.write_bytes(b"damage")
    with pytest.raises(CorruptSave):
        store.recover()
    assert store.path.read_bytes() == b"damage"


def test_multiple_processes_do_not_overwrite_each_other():
    import subprocess
    import sys

    from petforge_bridge.storage.json_store import JsonStore

    code = (
        "from petforge_bridge.storage.json_store import JsonStore;"
        "s=JsonStore();"
        "[s.update(lambda d: {'g':d.get('g',0)+1}) for _ in range(5)]"
    )
    jobs = [subprocess.Popen([sys.executable, "-I", "-B", "-c", code]) for _ in range(3)]
    assert [p.wait(timeout=30) for p in jobs] == [0, 0, 0]
    assert JsonStore().read() == {"g": 15}
