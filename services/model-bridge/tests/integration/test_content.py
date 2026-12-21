from petforge_bridge.battle.run import route
from petforge_bridge.content import WORLD
from petforge_bridge.meta.progress import ALL


def test_reachable_content_counts():
    assert len(ALL) == len(set(ALL)) >= 20
    assert len(WORLD["enemies"]) == 5 and len(WORLD["bosses"]) == 2
    routes = [route(i, 4) for i in range(100)]
    assert all(len(set(row)) == 4 for row in routes)
    assert {e["key"] for e in WORLD["enemies"]} == {key for row in routes for key in row[:3]}
    assert {e["key"] for e in WORLD["bosses"]} == {row[-1] for row in routes}


def test_every_relic_can_be_taken_without_reroll():
    from petforge_bridge.meta.progress import offers, take
    from petforge_bridge.schema.profile import Profile, Run

    seen = set()
    for i in range(120):
        available = offers(i, 1, ())
        for key in available:
            p = Profile(run=Run(phase="camp", offers=available))
            after = take(p, key)
            assert after.run.relics == (key,) and not after.run.offers
            seen.add(key)
    assert len(seen) == 15


def test_speed_can_change_first_actor_in_the_playable_enemy_pool():
    from fixtures.cards import card

    from petforge_bridge.battle.run import encounter
    from petforge_bridge.schema.profile import Run

    base = Run(route=("owl", "crab", "frog", "fox"))
    faster = card({"kind": "speed", "amount": 2}, scope="run")
    assert encounter(base).first == "foe"
    assert encounter(base.model_copy(update={"cards": (faster,)})).first == "pet"


def test_content_substitution_and_actual_chain_depth():
    from fixtures.cards import card

    from petforge_bridge.battle.engine import cast, equip, receive
    from petforge_bridge.schema.battle import Perk
    from petforge_bridge.simulate import stats

    payload = [
        {"kind": "guard", "amount": 4},
        {"kind": "break_back", "amount": 10},
        {"kind": "echo_guard", "amount": 5},
    ]
    cases = []
    for title in ["荆棘被单", "毫不相干的名字"]:
        c = card(*payload, name=title, energy=4)
        b = receive(cast(equip([c]), c.uid), 7)
        assert stats(b)["causal_depth"] >= 4
        cases.append((b.pet.hp, b.foe.hp, b.pet.guard))
    assert cases[0] == cases[1]
    substitute = Perk(name="任意遗物", kind="break_back", uid="alt", value=7)
    wall = card({"kind": "guard", "amount": 5})
    alt = receive(cast(equip([wall], innate=(substitute,)), wall.uid), 5)
    assert alt.foe.hp == 53 and alt.events[-1].source == substitute.name
