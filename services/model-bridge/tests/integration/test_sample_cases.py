from petforge_bridge.battle.run import begin, collect, step
from petforge_bridge.compiler.api import confirm
from petforge_bridge.compiler.fusion import complete, plan
from petforge_bridge.compiler.routes import forge
from petforge_bridge.meta.progress import take
from petforge_bridge.meta.strategies import teach
from petforge_bridge.schema.profile import Profile


def teaching(seed):
    p = begin(Profile(), seed)
    for _ in range(3):
        p = step(p, "pounce")
        if not p.run.battle.winner:
            p = step(p)
    return collect(p)


def test_failed_piece_becomes_a_clock_engine_component():
    p = take(teaching(2), "clock")
    for name, i in [("月牙爪", 0), ("小被子", 2)]:
        p = confirm(
            forge(p, name=name, source="template", index=i, token="c" + str(i)), "c" + str(i)
        )
    job = plan(p, token="f", mode="chaos", materials=[c.uid for c in p.run.cards])
    p = complete(job, "f", 0, True)
    assert p.library[-1].failed
    b = step(begin(p), p.run.pinned)
    if "nap" not in b.run.battle.hand:
        raise AssertionError("缺牌")
    b = step(step(b), "nap").run.battle
    triggers = [e for e in b.events if e.kind in ("sleep", "wake", "wake_guard")]
    assert [e.kind for e in triggers] == ["sleep", "wake", "wake_guard"]
    assert triggers[-1].uid == p.run.pinned
    clean = p.model_copy(update={"run": p.run.model_copy(update={"relics": ()})})
    no_clock = step(step(step(begin(clean), clean.run.pinned)), "nap").run.battle
    assert no_clock.asleep and not any(e.kind == "wake_guard" for e in no_clock.events)


def test_regular_guard_evolves_into_real_break_damage():
    p = teaching(22)
    p = confirm(forge(p, name="竹壳", source="template", index=2, token="twig"), "twig")
    simple = step(step(step(step(begin(p), p.run.pinned)), "wait"))
    assert not any(e.kind == "break_back" for e in simple.run.battle.events)
    job = plan(p, token="up", mode="evolve", materials=(p.run.pinned,))
    upgraded = complete(job, "up", 1)
    assert upgraded.library[-1].parents == (p.run.pinned,)
    impact = step(step(step(step(begin(upgraded), upgraded.run.pinned)), "wait"))
    assert any(e.kind == "break_back" for e in impact.run.battle.events)
    assert impact.run.battle.foe.hp < simple.run.battle.foe.hp


def test_change_one_lesson_before_boss():
    from petforge_bridge.simulate import campaign

    for seed in range(40):
        p = campaign(seed, "guard", until=3)
        if p.run.phase == "camp" and p.run.cleared == 3:
            break
    assert p.run.phase == "camp" and p.run.cleared == 3
    a = teach(p, name="甲", phrase="开场就赖床")
    b = teach(p, name="乙", phrase="对手重击才赖床")
    x = step(begin(a)).run.battle
    y = step(begin(b)).run.battle
    assert x.used == {"nap": 1} and "nap" not in y.used
