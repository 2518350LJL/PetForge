"""营地处理旧卡后，教导、权限和持有仍指向正确的版本。"""

import pytest
from fixtures.forge import ids, pair

from petforge_bridge.battle.control import update_control
from petforge_bridge.battle.engine import cast, equip
from petforge_bridge.battle.run import begin, collect, step
from petforge_bridge.compiler.api import confirm
from petforge_bridge.compiler.blueprints import reproduce
from petforge_bridge.compiler.routes import forge
from petforge_bridge.meta.settlement import release, restart
from petforge_bridge.meta.strategies import teach
from petforge_bridge.schema.battle import Control


def test_asleep_requires_a_wake_action_before_payment():
    original = pair()
    raw = {
        "name": "起床",
        "element": "木",
        "effects": [{"kind": "hit", "amount": 8}],
        "constraints": [{"kind": "when", "condition": "asleep"}],
    }
    with pytest.raises(ValueError, match="唤醒"):
        forge(original, token="bad", source="manual", manual=raw, name=raw["name"])
    raw = {**raw, "effects": [{"kind": "wake"}, *raw["effects"]]}
    p = confirm(forge(original, token="ok", source="manual", manual=raw, name=raw["name"]), "ok")
    assert p.run.seeds == original.run.seeds - 1
    uid = p.run.pinned
    assert cast(equip(p.run.cards, asleep=1), uid).foe.hp < 60


def first_pet_action(camp, seed):
    game = begin(camp)
    b = game.run.battle
    assert b.first == ("foe" if seed == 1 else "pet")
    if b.actor == "foe":
        game = step(game)
        assert not any(e.kind == "cast" for e in game.run.battle.events)
    assert game.run.battle.actor == "pet" and game.run.battle.turn == 1
    return step(game).run.battle


@pytest.mark.parametrize("seed", [22, 1])
def test_recreated_copy_obeys_a_lesson_taught_to_an_earlier_copy(seed):
    p = pair()
    uid = ids(p)[0]
    p = reproduce(release(p, uid), uid)
    copy = ids(p)[-1]
    p = teach(p, name="用旧版", orders=[{"uid": copy, "when": "opening"}])
    p = begin(p)
    while not p.run.battle.winner:
        p = step(p, "wait" if p.run.battle.actor == "pet" else "auto")
    p = begin(restart(collect(p), seed=seed))
    while not p.run.battle.winner:
        p = step(p)
    p = collect(p)
    same_name = forge(p, name="纸盾", token="t", source="template", index=0)
    p = confirm(same_name, "t")
    b = first_pet_action(p, seed)
    assert any("缺少" in e.text for e in b.events)
    again = reproduce(p, uid)
    b = first_pet_action(again, seed)
    assert any(e.kind == "teach" for e in b.events)
    assert b.used == {again.run.pinned: 1}


def test_removed_locks_never_block_takeover():
    p = pair()
    a, b = ids(p)
    ctrl = Control(mode="allow", locked=(a,), allowed=(b, a), reserve=1)
    p = p.model_copy(update={"run": p.run.model_copy(update={"control": ctrl})})
    p = begin(release(p, a))
    after = update_control(p, {"takeover": True})
    c = after.run.battle.control
    assert c.takeover and not c.locked and c.allowed == (b,) and c.reserve == 1
