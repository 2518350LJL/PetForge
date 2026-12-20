import pytest
from fixtures.cards import card

from petforge_bridge.battle.engine import cast, equip
from petforge_bridge.schema.battle import Fighter


def test_real_cost_locks_until_low_hp():
    ward = card(
        {"kind": "hit", "amount": 16}, energy=2, constraints=[{"kind": "when", "condition": "low"}]
    )
    b = equip([ward])
    with pytest.raises(ValueError, match="条件"):
        cast(b, ward.uid)
    injured = b.model_copy(update={"pet": Fighter(name="猫", hp=15)})
    assert cast(injured, ward.uid).pet.energy == injured.pet.energy - 2


def test_lifesteal_must_land_its_own_hit():
    double = card({"kind": "hit", "amount": 8}, {"kind": "drain", "amount": 2})
    b = equip([double], pet=Fighter(name="猫", hp=15), foe=Fighter(name="敌", hp=8))
    assert cast(b, double.uid).pet.hp == 15


def test_hand_pin_cost_and_threat():
    from petforge_bridge.battle.availability import reason
    from petforge_bridge.schema.battle import Move

    play_dead = card(
        {"kind": "dodge", "turns": 1}, constraints=[{"kind": "when", "condition": "threat"}]
    )
    legal = equip([play_dead], hand=(), pinned=play_dead.uid, intent=Move(name="重击", threat=True))
    normal = legal.model_copy(update={"pinned": None})
    assert not reason(legal, play_dead)
    assert "抽" in reason(normal, play_dead)
    assert not reason(normal.model_copy(update={"hand": (play_dead.uid,)}), play_dead)
    for state, why in [
        (legal.model_copy(update={"pet": Fighter(name="猫", energy=1)}), "能量"),
        (legal.model_copy(update={"intent": Move(name="一下")}), "条件"),
    ]:
        assert why in reason(state, play_dead)
        with pytest.raises(ValueError, match=why):
            cast(state, play_dead.uid)
        assert not state.used and not state.events
