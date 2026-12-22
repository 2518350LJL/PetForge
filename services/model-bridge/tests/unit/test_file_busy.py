from pathlib import Path

import pytest

from petforge_bridge.storage.json_store import JsonStore


def test_windows_transient_denial_does_not_repeat_a_transaction(monkeypatch):
    store = JsonStore()
    store.update(lambda _: {"ore": 10})
    attempts = []
    calls = []
    original = Path.replace

    def replace(path, target):
        if target in (store.path, store.backup) and target not in attempts:
            attempts.append(target)
            error = PermissionError("busy")
            error.winerror = 5
            raise error
        return original(path, target)

    monkeypatch.setattr(Path, "replace", replace)

    def spend(data):
        calls.append(data["ore"])
        return {"ore": data["ore"] - 1}

    assert store.update(spend) == {"ore": 9}
    assert calls == [10] and attempts == [store.path, store.backup]
    assert store.backup.read_bytes() == store.path.read_bytes()


def test_permanent_failure_is_not_swallowed(monkeypatch):
    store = JsonStore()
    store.update(lambda _: {"ore": 10})
    old = store.path.read_bytes()

    def denied(*_):
        raise PermissionError("denied")

    monkeypatch.setattr(Path, "replace", denied)
    with pytest.raises(PermissionError):
        store.update(lambda _: {"ore": 0})
    assert store.path.read_bytes() == old
