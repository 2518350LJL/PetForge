import pytest
from fixtures.forge import pair

from petforge_bridge.battle.effects import enter_sleep, wake
from petforge_bridge.battle.engine import receive
from petforge_bridge.battle.run import begin, collect, step
from petforge_bridge.schema.actions import validate_action
from petforge_bridge.service import Game


def test_real_lab_conditions_and_price():
    from petforge_bridge.meta.workbench import compare, inscribe

    start = pair()
    assert compare(start) == compare(start)
    plans = compare(start)
    assert plans["break"]["cost"] == 1 and plans["wake"]["cost"] == 3
    for signal, other in [("break", "wake"), ("wake", "break")]:
        option = plans[signal]
        assert option["outcomes"] == {signal: 8, other: 0}
        paid = inscribe(start, signal)
        assert paid.run.ore == start.run.ore - option["cost"]
        assert paid.run.seeds == start.run.seeds and paid.library == start.library
        p = begin(paid)
        b = p.run.battle
        guarded = b.model_copy(update={"pet": b.pet.model_copy(update={"guard": 4})})
        broken = receive(guarded, 5)
        awake = wake(enter_sleep(b, 1, "练习", "nap"))
        for event, after in [("break", broken), ("wake", awake)]:
            assert b.foe.hp - after.foe.hp == option["outcomes"][event]
            triggers = [e for e in after.events if e.uid == "trial_rule"]
            assert bool(triggers) == (event == signal)
            if triggers:
                assert triggers[0].cause and triggers[0].amount == 8
        with pytest.raises(ValueError):
            inscribe(p, signal)
        while not p.run.battle.winner:
            p = step(p)
        assert collect(p).run.trial_rule is None


def test_client_cannot_invent_result_or_use_two_triggers():
    from petforge_bridge.meta.workbench import inscribe

    g = Game()
    p = g.apply(lambda _: pair())
    with pytest.raises(ValueError):
        validate_action("inscribe", {"trigger": "wake", "price": 0, "effect": "win"})
    with pytest.raises(ValueError):
        inscribe(p, "any")
    with pytest.raises(ValueError, match="铸料"):
        inscribe(p.model_copy(update={"run": p.run.model_copy(update={"ore": 2})}), "wake")
    applied = g.apply(inscribe, "wake", receipt="one")
    assert g.apply(inscribe, "wake", receipt="one") == applied
    with pytest.raises(ValueError):
        g.apply(inscribe, "break", receipt="two")
    assert g.read() == applied
