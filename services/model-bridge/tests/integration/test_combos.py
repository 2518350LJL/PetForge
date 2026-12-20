from fixtures.cards import card

from petforge_bridge.battle.engine import cast, equip, receive
from petforge_bridge.battle.turns import advance
from petforge_bridge.schema.battle import Fighter, Perk


def test_sleep_only_counts_actual_damage_and_resets():
    from petforge_bridge.battle.effects import wake

    dream = card({"kind": "dream", "percent": 200}, uid="dream")
    nap = card({"kind": "sleep", "turns": 2}, uid="nap")
    b = equip([dream, nap], pet=Fighter(name="猫", hp=50, energy=10))
    b = cast(receive(b, 9), "dream")
    assert not b.dream_damage
    b = cast(b, "nap")
    b = b.model_copy(update={"pet": b.pet.model_copy(update={"guard": 6})})
    b = receive(receive(b, 9), 5)
    assert b.dream_damage == 8
    after = wake(b)
    assert after.foe.hp == 44 and not after.asleep and not after.dream_damage
    assert after.pet.hp == 33
    again = wake(cast(after, "nap"))
    assert again.foe.hp == 44 and again.pet.hp > 33
    assert wake(again) == again
    assert any(e.kind == "dream_hit" and e.uid == "dream" and e.amount == 16 for e in after.events)


def test_shield_break_and_counter_refills_once():
    b = equip(
        [],
        pet=Fighter(name="猫", guard=5),
        active=(
            Perk(kind="break_back", value=9, name="刺", uid="b"),
            Perk(kind="echo_guard", value=4, name="回", uid="c"),
        ),
    )
    untouched = receive(b, 2)
    assert untouched.foe.hp == 60 and untouched.pet.guard == 3
    hit = receive(untouched, 3)
    assert hit.foe.hp == 51 and hit.pet.guard == 4 and hit.pet.hp == 60
    assert [e.kind for e in hit.events][-2:] == ["break_back", "echo_guard"]
    assert hit.events[-1].cause == hit.events[-2].seq
    assert receive(hit, 0).pet.guard == 4
    assert receive(b.model_copy(update={"active": b.active[1:]}), 5).foe.hp == 60


def test_alarm_actual_sleep_wake_and_no_sleep_negative():
    combo = card(
        {"kind": "sleep", "turns": 1},
        {"kind": "wake_hit", "amount": 6},
        {"kind": "alarm"},
        uid="combo",
        energy=3,
    )
    plain = equip([combo])
    b = cast(plain, "combo")
    assert b.foe.hp == 54 and not b.asleep
    assert [e.kind for e in b.events if e.kind in ("sleep", "wake", "wake_hit")] == [
        "sleep",
        "wake",
        "wake_hit",
    ]
    no_sleep = card({"kind": "wake"})
    idle = cast(equip([no_sleep], active=b.active), no_sleep.uid)
    assert idle.foe.hp == 60 and not any(e.kind == "wake_hit" for e in idle.events)


def test_legal_long_chain_completes_and_non_progressing_cycle_stops():
    from petforge_bridge.battle.effects import enter_sleep

    active = tuple(
        Perk(uid=f"guard{i}", kind="wake_guard", name="晨光", value=2) for i in range(14)
    )
    alarm = Perk(kind="alarm", value=1, uid="clock", name="铃")
    b = enter_sleep(equip([], active=(alarm, *active)), 1, "小憩", "nap")
    assert b.pet.guard == 28 and not any(e.kind == "stop" for e in b.events)
    abnormal = Perk(uid="legacy", kind="sleep_again", name="无穷旧规则", value=1)
    bad = enter_sleep(equip([], active=(alarm, abnormal)), 1, "小憩", "nap")
    assert any(e.kind == "stop" and "循环" in e.text for e in bad.events)
    assert len(bad.events) < 16


def test_real_clock_and_timed_wake_do_not_mix():
    nap = card({"kind": "sleep", "turns": 1}, uid="nap")
    b = equip([nap], active=(Perk(kind="dream", value=200, name="梦", uid="d"),))
    after = advance(advance(b, "nap"))
    assert after.foe.hp == 44 and after.awake_turn == after.turn
    assert not after.dream_damage and not after.asleep
