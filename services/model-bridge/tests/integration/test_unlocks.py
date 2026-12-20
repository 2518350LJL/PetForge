import pytest

from petforge_bridge.battle.run import begin, collect, step
from petforge_bridge.compiler.api import confirm
from petforge_bridge.compiler.routes import forge
from petforge_bridge.schema.profile import Profile


def finish(p, cmd="auto"):
    for _ in range(70):
        if p.run.battle.actor == "end":
            return collect(p)
        p = step(p, cmd if p.run.battle.actor == "pet" else "auto")
    pytest.fail("战斗无法结束")


def test_locked_dream_becomes_real_after_progress():
    from petforge_bridge.meta.progress import snapshot

    p = finish(begin(Profile(), seed=22))
    raw = {
        "name": "起床气",
        "element": "水",
        "energy": 2,
        "effects": [{"kind": "dream", "percent": 200}],
    }
    p = forge(p, token="a", source="manual", name="起床气", manual=raw)
    assert p.run.draft.missing == ("dream",)
    with pytest.raises(ValueError):
        confirm(p, "a")
    from petforge_bridge.compiler.api import cancel

    p = finish(begin(cancel(p, "a")))
    assert "dream" in snapshot(p).opened and p.ideas
    p = confirm(forge(p, token="b", source="manual", name="起床气", manual=raw), "b")
    b = step(begin(p), p.run.pinned).run.battle
    assert any(e.kind == "armed" and e.text == "dream" for e in b.events)
    p = confirm(forge(p, token="c", source="manual", name="好梦", manual=raw), "c")
    assert len(p.library) == 2


def test_reward_replay_is_safe_and_restart_keeps_only_permanent():
    from petforge_bridge.meta.progress import award
    from petforge_bridge.meta.settlement import bind, restart

    p = finish(begin(Profile(), seed=19))
    p = confirm(forge(p, token="c", source="template", name="星云", index=7), "c")
    assert "rare" in p.achievements
    assert award(p, ["rare"]) == p
    p = bind(p, p.run.pinned)
    p = finish(begin(p), "wait")
    assert p.run.phase == "end" and p.run.battle.winner == "foe"
    new = restart(p, seed=20)
    assert new.signatures == p.signatures and new.achievements == p.achievements
    assert new.library == p.library and new.run.uid != p.run.uid
    assert not new.run.cards and new.run.seeds == 0 and not new.run.relics
    assert new.xp == p.xp and new.memory and new.run.ore == p.carry
    assert new.personality


def test_stars_are_real_and_accounted_once():
    p = finish(begin(Profile(), seed=22))
    assert p.xp == p.run.stars[0] > 0 and p.run.hourglasses == 1
    assert len(p.run.offers) == 3
    with pytest.raises(ValueError):
        collect(p)


@pytest.mark.parametrize("xp,free", [(0, 0), (6, 1), (14, 2), (24, 3)])
def test_bringing_bound_cards_and_first_to_third_free(xp, free):
    from fixtures.forge import ids, pair

    from petforge_bridge.meta.progress import snapshot
    from petforge_bridge.meta.settlement import restart

    p = pair()
    p = confirm(forge(p, name="三", source="template", index=1, token="c"), "c")
    from petforge_bridge.meta.progress import bond_slots

    carried = ids(p)[: bond_slots(p.model_copy(update={"xp": xp}))]
    p = p.model_copy(
        update={
            "xp": xp,
            "signatures": carried,
            "free_signatures": free,
            "run": p.run.model_copy(update={"phase": "end", "settled": True}),
        }
    )
    new = restart(p, seed=51)
    b = begin(new, carry=carried)
    assert snapshot(b).used == len(carried) - free and b.run.carried == carried
    assert b.run.pinned == carried[0]
    assert snapshot(begin(new, carry=())).used == 0
    with pytest.raises(ValueError):
        begin(new, carry=("other",))
