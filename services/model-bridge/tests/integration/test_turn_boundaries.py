import pytest
from fixtures.cards import card

from petforge_bridge.battle.engine import equip
from petforge_bridge.battle.turns import advance, dangerous
from petforge_bridge.presenter import preview
from petforge_bridge.schema.battle import Fighter, Move
from petforge_bridge.schema.profile import Profile, Run


def test_faster_foe_warns_about_its_next_action_not_previous_one():
    light = Move(name="轻击")
    heavy = Move(name="重击", power=9, threat=True)
    ward = card(
        {"kind": "guard", "amount": 11}, constraints=[{"kind": "when", "condition": "threat"}]
    )
    b = advance(equip([ward], first="foe", actor="foe", intent=light, pattern=(light, heavy)))
    assert b.intent == heavy and dangerous(b)
    p = Profile(run=Run(phase="battle", battle=b))
    projected = preview(p, ward.uid)
    assert projected["cost"] == 2 and projected["energy"] == 4
    guarded = advance(b, ward.uid)
    assert advance(guarded).pet.hp == b.pet.hp - 6
    with pytest.raises(ValueError, match="条件"):
        advance(advance(guarded), ward.uid)


def test_dot_keeps_the_cast_identity_for_both_ticks():
    flame = card({"kind": "burn", "amount": 4}, name="火花", uid="mine")
    b = advance(advance(equip([flame]), flame.uid))
    b = advance(advance(b, "wait"))
    ticks = [e for e in b.events if e.kind == "burn_hit"]
    assert len(ticks) == 2
    for event in ticks:
        assert event.uid == flame.uid and event.source == "火花" and event.cause
        assert b.events[event.cause - 1].kind == "burn"


def test_guard_policy_arms_break_even_with_free_echo_guard():
    from petforge_bridge.schema.battle import Perk
    from petforge_bridge.simulate import policy

    combo = card(
        {"kind": "break_back", "amount": 7}, {"kind": "echo_guard", "amount": 4}, uid="combo"
    )
    wall = card({"kind": "guard", "amount": 8}, uid="wall")
    b = equip([wall, combo], innate=(Perk(kind="echo_guard", value=6, name="针", uid="needle"),))
    assert policy(b, "guard") == "combo"
    active = advance(b, "combo")
    after = advance(active)
    thin = after.model_copy(update={"pet": Fighter(name="猫", guard=1)})
    assert policy(thin, "guard") == "wait"


def test_legal_attack_with_overkill_keeps_kind_and_causal_source():
    blast = card({"kind": "hit", "amount": 12})
    b = equip([blast], foe=Fighter(name="菇", hp=4))
    after = advance(b, blast.uid)
    evt = next(e for e in after.events if e.kind == "hit")
    assert evt.amount == 4 and "实扣" in evt.text and after.winner == "pet"
