import pytest

from petforge_bridge.battle.run import begin, step
from petforge_bridge.schema.battle import Control
from petforge_bridge.schema.profile import Profile, Run
from petforge_bridge.service import Game


def setup():
    g = Game()
    g.apply(
        lambda _: Profile(
            run=Run(phase="camp", cleared=1, ore=0, seeds=0, route=("bud", "crab", "frog", "fox"))
        )
    )
    return g


def test_only_one_lesson_changes_first_action_and_never_pays():
    from petforge_bridge.meta.strategies import prepare, select, teach

    g = setup()
    p = g.read()
    a = prepare(p, name="躺平", phrase="开场就赖床")
    b = prepare(p, name="躺平", phrase="等岩蟹预告重击才赖床")
    assert g.read() == p and a.orders[0].when != b.orders[0].when
    p = g.apply(teach, name="开局睡", phrase="开场就赖床")
    early = step(begin(p))
    assert early.run.battle.used == {"nap": 1}
    p = g.apply(teach, name="有事再睡", phrase="等岩蟹预告重击才赖床")
    assert not p.run.ore and not p.run.seeds and len(p.lessons) == 2
    late = step(begin(p))
    assert late.run.battle.used != {"nap": 1}
    shot = step(step(late))
    assert shot.run.battle.used["nap"] == 1
    assert any(e.kind == "teach" and "重击" in e.text for e in shot.run.battle.events)
    assert select(p, p.lessons[0].uid).active_lesson == p.lessons[0].uid
    assert Game().read() == p
    assert step(begin(p)).run.battle == late.run.battle


def test_manual_must_respect_lock_and_missing_skills():
    from petforge_bridge.meta.strategies import prepare, teach

    g = setup()
    p = g.apply(teach, name="守卫", orders=[{"uid": "wall", "when": "opening"}], fallback="wait")
    active = step(begin(p))
    assert active.run.battle.used == {"wall": 1}
    for control, reason in [
        (Control(locked=("wall",)), "锁"),
        (Control(mode="manual"), "手动"),
        (Control(reserve=4), "预留"),
    ]:
        q = p.model_copy(update={"run": p.run.model_copy(update={"control": control})})
        b = step(begin(q)).run.battle
        assert not b.used and any(reason in e.text for e in b.events)
    with pytest.raises(ValueError):
        prepare(p, name="作弊", orders=[{"uid": "no-card", "when": "opening"}])
    with pytest.raises(ValueError):
        prepare(p, name="改牌", phrase="开场铁壁，额外加10点反伤")
    b = step(begin(p), "pounce").run.battle
    assert b.used == {"pounce": 1}
