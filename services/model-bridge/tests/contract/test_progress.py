import pytest


def test_version_unlocks_ownership_and_stale_snapshots():
    from petforge_bridge.meta.progress import Profile, check, snapshot

    game = Profile()
    view = snapshot(game)
    assert view.capacity == 3 and view.used == 0 and view.seeds == 0
    assert "hit" in view.opened and "dream" not in view.opened
    assert view == snapshot(game)
    with pytest.raises(ValueError, match="解锁"):
        check(view, ("dream",))
    with pytest.raises(ValueError, match="支持"):
        check(view, ("delete_enemy",))
    check(view, ("guard", "attack"))
    for stale in (
        view.model_copy(update={"run_id": "other"}),
        view.model_copy(update={"revision": 1}),
    ):
        with pytest.raises(ValueError, match="过期"):
            check(view, ("hit",), stale)
    assert game == Profile()
