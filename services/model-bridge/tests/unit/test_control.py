from fixtures.cards import card

from petforge_bridge.battle.engine import equip
from petforge_bridge.battle.turns import advance


def test_manual_lock_allow_list_takeover_and_reserve():
    from petforge_bridge.battle.control import configure
    from petforge_bridge.schema.battle import Fighter

    wall = card({"kind": "guard", "amount": 12}, uid="wall", energy=5)
    poke = card({"kind": "hit", "amount": 5}, uid="poke", energy=1)
    b = equip([wall, poke], pinned="wall", pet=Fighter(name="猫", energy=6))
    assert advance(b).used == {"wall": 1}
    locked = configure(b, locked=("wall",))
    assert advance(locked).used == {"poke": 1}
    assert advance(locked, "wall").used == {"wall": 1}
    for mode in ("manual", "allow"):
        s = configure(b, mode=mode)
        assert not advance(s).used and advance(s).foe.hp < b.foe.hp
        if mode == "allow":
            assert advance(configure(s, allowed=("poke",))).used == {"poke": 1}
    reserved = configure(b, reserve=5)
    assert advance(reserved).used == {"poke": 1}
    assert advance(reserved, "wall").pet.energy == 1
    equal = reserved.model_copy(update={"pet": reserved.pet.model_copy(update={"energy": 5})})
    assert not advance(equal).used
    for _ in range(3):
        held = configure(locked, takeover=True)
        assert not advance(held).used and held.step == b.step
        locked = configure(held, takeover=False)
        assert advance(locked).used == {"poke": 1}
    assert locked.pet.energy == 6 and locked.control.locked == ("wall",)
