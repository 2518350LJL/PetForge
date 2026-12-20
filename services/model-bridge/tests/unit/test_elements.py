import pytest
from fixtures.cards import card

from petforge_bridge.schema.battle import Fighter


@pytest.mark.parametrize(
    "a,b", [("金", "木"), ("木", "土"), ("土", "水"), ("水", "火"), ("火", "金")]
)
def test_matrix(a, b):
    from petforge_bridge.battle.elements import factor, scaled

    assert factor(a, b) > 100 > factor(b, a)
    assert factor(a, a) == 100
    assert scaled(20, a, b) > 20 > scaled(20, b, a)
    assert factor("金", "水") == 100


def test_card_choice_changes_real_damage():
    from petforge_bridge.battle.engine import cast, equip

    foe = Fighter(name="敌", element="木")

    def amount(element):
        c = card({"kind": "hit", "amount": 10}, element=element)
        return cast(equip([c], foe=foe), c.uid).events[-1].amount

    assert amount("金") > amount("火") > amount("土")


def test_run_scope_derived_per_source():
    from petforge_bridge.battle.elements import attributes

    up1 = card({"kind": "attack", "amount": 2}, uid="one", scope="run")
    up2 = card({"kind": "attack", "amount": 3}, uid="two", scope="run")
    pet = Fighter(name="猫")
    both, refs = attributes(pet, [up1, up2])
    assert both.attack == pet.attack + 5 and {x.uid for x in refs} == {"one", "two"}
    reduced, refs = attributes(pet, [up2])
    assert reduced.attack == pet.attack + 3 and refs[0].uid == "two"
