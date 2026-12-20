import pytest
from fixtures.forge import ids, pair

from petforge_bridge.battle.run import begin, collect, step
from petforge_bridge.service import Game


def merge(p, token="mix"):
    from petforge_bridge.compiler.fusion import plan
    from petforge_bridge.meta.settlement import commit

    return commit(plan(p, mode="focus", token=token, materials=ids(p)[:2]), token, 0)


def test_upgrade_then_undo_exact_materials_and_reward(monkeypatch):
    from pathlib import Path

    from petforge_bridge.compiler.fusion import plan
    from petforge_bridge.meta.settlement import commit, undo

    g = Game()
    p = pair()
    evolved = commit(plan(p, mode="evolve", token="ev", materials=ids(p)[:1]), "ev", 1)
    assert evolved.library[-1].level == 2
    result = g.apply(lambda _: merge(evolved))
    assert result.run.hourglasses == 1 and len(result.run.cards) == 1
    assert result.run.ore < evolved.run.ore
    item = ids(result)[0]
    with pytest.raises(ValueError):
        g.apply(undo, "other")

    def fail(*a):
        raise OSError("power loss")

    with monkeypatch.context() as m:
        m.setattr(Path, "replace", fail)
        with pytest.raises(OSError):
            g.apply(undo, item)
    assert Game().read() == result
    recovered = g.apply(undo, item, receipt="undo")
    assert g.apply(undo, item, receipt="undo") == recovered
    assert recovered.run.hourglasses == 0 and recovered.run.ore == result.run.ore
    assert (
        recovered.run.cards == evolved.run.cards and recovered.achievements == result.achievements
    )
    assert recovered.library[-1].lost_in == result.run.uid
    with pytest.raises(ValueError):
        g.apply(undo, item)


def test_used_missing_no_glass_and_no_space():
    from petforge_bridge.compiler.api import confirm
    from petforge_bridge.compiler.fusion import plan
    from petforge_bridge.compiler.routes import forge
    from petforge_bridge.meta.settlement import commit, undo

    p = merge(pair())
    product = ids(p)[0]
    with pytest.raises(ValueError):
        undo(p.model_copy(update={"run": p.run.model_copy(update={"hourglasses": 0})}), product)
    q = begin(p)
    while not q.run.battle.winner:
        q = step(q)
    q = collect(q)
    with pytest.raises(ValueError):
        undo(q, product)
    upgraded = commit(plan(p, mode="evolve", token="ev", materials=(product,)), "ev", 0)
    with pytest.raises(ValueError):
        undo(upgraded, product)
    while len(ids(p)) < 3:
        t = "extra" + str(len(ids(p)))
        p = confirm(forge(p, name="纸", source="template", index=2, token=t), t)
    with pytest.raises(ValueError, match="槽"):
        undo(p, product)


@pytest.mark.parametrize("winner", ["pet", "foe"])
@pytest.mark.parametrize("ore,amount", [(0, 0), (7, 2), (26, 7), (27, 8), (30, 8), (500, 8)])
def test_carry_only_once(winner, ore, amount):
    from petforge_bridge.meta.settlement import finish, restart

    p = begin(pair())
    b = p.run.battle.model_copy(update={"actor": "end", "winner": winner})
    p = p.model_copy(
        update={"run": p.run.model_copy(update={"phase": "end", "battle": b, "ore": ore})}
    )
    settled = finish(p)
    assert settled.carry == amount and finish(settled) == settled
    fresh = restart(settled, seed=66)
    assert (
        fresh.run.ore == amount and fresh.carry == 0 and not fresh.run.seeds and not fresh.run.cards
    )
    assert fresh.run.battle is None and fresh.run.phase == "ready"
    with pytest.raises(ValueError):
        restart(fresh)
