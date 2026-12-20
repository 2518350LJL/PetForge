import pytest
from fixtures.cards import card

from petforge_bridge.battle.engine import equip
from petforge_bridge.schema.battle import Fighter, Move


def position(hits=1):
    wall = card({"kind": "guard", "amount": 10})
    return equip(
        [wall],
        foe=Fighter(name="岩蟹", attack=10),
        intent=Move(name="重钳", threat=True, hits=hits),
        seed=13,
    )


def test_before_after_and_independent_actions():
    from petforge_bridge.battle.turns import advance

    b = position()
    protected = advance(advance(b, "stone"))
    late = advance(advance(b, "wait"))
    assert late.pet.hp == 50 and protected.pet.hp == 60
    assert late.events != protected.events
    guarded = advance(late, "stone")
    assert guarded.pet.hp == late.pet.hp and advance(guarded).pet.hp == 50
    with pytest.raises(ValueError):
        advance(advance(b, "wait"), "stone")


def test_multihit_is_one_action():
    from petforge_bridge.battle.turns import advance

    b = advance(advance(position(2), "wait"))
    damage = [e for e in b.events if e.kind == "damage"]
    assert len(damage) == 2 and b.pet.hp == 40
    assert damage[0].step == damage[1].step and damage[0].seq < damage[1].seq


def test_pause_speed_and_actions():
    from petforge_bridge.battle.turns import advance, dangerous

    b = position()
    assert dangerous(b) and not dangerous(b.model_copy(update={"intent": Move(name="挠")}))
    assert advance(b, paused=True) is b
    p = q = b
    for _ in range(4):
        p = advance(p, "auto")
        q = advance(advance(q, paused=True), "auto", speed=3)
    assert p == q and p.events
