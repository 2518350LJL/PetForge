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
