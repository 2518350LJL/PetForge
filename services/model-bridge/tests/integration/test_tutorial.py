import pytest

from petforge_bridge.compiler.api import confirm, request
from petforge_bridge.service import Game


def test_teach_win_reject_rename_and_cast():
    from petforge_bridge.battle.run import begin, collect, step
    from petforge_bridge.compiler.fallback import choose

    g = Game()
    p = g.apply(begin, seed=21, length=3)
    assert p.run.tutorial and p.run.phase == "battle"
    for _ in range(100):
        if p.run.battle.actor == "end":
            break
        p = g.apply(step, "auto")
    assert p.run.battle.winner == "pet"
    p = g.apply(collect)
    assert p.run.cleared == 1 and p.run.phase == "camp" and p.run.seeds
    with pytest.raises(ValueError):
        g.apply(request, "", "", token="fail", source="manual")
    assert g.read().run.seeds == p.run.seeds
    g.apply(choose, 0, "喵喵盾", token="first")
    c = g.apply(confirm, "first").run.cards[-1]
    p = g.apply(begin)
    assert p.run.battle.pinned == c.uid
    p = g.apply(step, c.uid)
    assert any(e.kind == "cast" and e.uid == c.uid for e in p.run.battle.events)
