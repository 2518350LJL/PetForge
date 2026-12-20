import pytest
from fixtures.forge import ids, pair

from petforge_bridge.service import Game


def test_same_title_versions_and_lost_recipe_gate():
    from petforge_bridge.compiler.api import confirm
    from petforge_bridge.compiler.blueprints import reproduce
    from petforge_bridge.compiler.fusion import plan
    from petforge_bridge.compiler.routes import forge
    from petforge_bridge.meta.progress import snapshot
    from petforge_bridge.meta.settlement import commit, undo
    from petforge_bridge.schema.profile import Run

    g = Game()
    p = g.apply(lambda _: pair())
    p = g.apply(forge, token="v2", name="小爪", source="template", index=3)
    p = g.apply(confirm, "v2")
    assert p.library[-1].card.rule.name == p.library[1].card.rule.name
    assert p.library[-1].card.rule != p.library[1].card.rule
    g.apply(plan, mode="focus", token="m", materials=ids(p)[:2])
    uid = g.apply(commit, "m", 0).library[-1].card.uid
    g.apply(undo, uid)
    with pytest.raises(ValueError, match="当局"):
        Game().apply(reproduce, uid)
    before = g.apply(lambda p: p.model_copy(update={"run": Run(phase="camp", uid="new", ore=1)}))
    with pytest.raises(ValueError, match="铸料"):
        g.apply(reproduce, uid)
    assert g.read() == before
    before = g.apply(lambda p: p.model_copy(update={"run": p.run.model_copy(update={"ore": 50})}))
    after = g.apply(reproduce, uid, receipt="copy")
    assert g.apply(reproduce, uid, receipt="copy") == after
    assert after.run.cards[0].rule == p_from(g, uid) and snapshot(after).used == 1
    assert after.run.ore < before.run.ore
    for i in (1, 2):
        entry = after.library[i].card
        item = g.apply(reproduce, entry.uid).run.cards[-1]
        assert item.rule == entry.rule


def p_from(g, uid):
    return next(e.card.rule for e in g.read().library if e.card.uid == uid)
