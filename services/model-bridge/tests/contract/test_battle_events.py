import pytest
from fixtures.cards import card, mirror

from petforge_bridge.battle.engine import cast, equip, receive
from petforge_bridge.schema.models import Proposal


@pytest.mark.parametrize("shield,hp,back", [(0, 48, 6), (4, 52, 4), (12, 60, 0), (13, 60, 0)])
def test_fixed_rule_reflects_actual_damage_and_has_trace(shield, hp, back):
    b = equip([mirror()])
    before = b.model_copy(update={"pet": b.pet.model_copy(update={"guard": shield})})
    active = cast(before, "mirror")
    after = receive(active, 12)
    assert after.pet.hp == hp and after.foe.hp == 60 - back
    assert before.pet.hp == 60 and not before.events
    if back:
        event = after.events[-1]
        assert event.kind == "reflect" and event.amount == back and event.version == 1
        assert event.uid == "mirror" and event.source == "半面镜"
        assert after.events[event.cause - 1].amount == 12 - shield
        assert receive(after, 8).foe.hp == after.foe.hp
    else:
        assert not any(e.kind == "reflect" for e in after.events)
    assert receive(before, 12).foe.hp == 60
    assert after == receive(active, 12)


def test_bad_inputs_do_not_produce_actions():
    fake = Proposal.model_validate(mirror().rule.model_dump())
    with pytest.raises(ValueError):
        equip([fake])
    with pytest.raises(ValueError):
        equip([mirror(), mirror()])
    with pytest.raises(ValueError):
        cast(equip([mirror()]), "not_mine")
    with pytest.raises(ValueError):
        receive(equip([]), -7)
    with pytest.raises(ValueError):
        equip([card({"kind": "guard", "amount": 4}).model_copy(update={"version": 9})])
