"""复核铸造占用、撤销资格、奖励重放和失效输入。全部使用内存局面。"""

import pytest
from fixtures.forge import ids, pair

from petforge_bridge.battle.run import begin
from petforge_bridge.compiler.api import offer, request
from petforge_bridge.compiler.blueprints import reproduce
from petforge_bridge.compiler.fusion import complete, plan
from petforge_bridge.meta.progress import favorite, take
from petforge_bridge.meta.settlement import bind, discard_plan, finish, pin, release, undo
from petforge_bridge.meta.strategies import prepare, select
from petforge_bridge.schema.models import Proposal


def test_open_plan_is_exclusive_and_cancellation_is_free():
    p = pair()
    a, b = ids(p)
    pending = plan(p, token="job", mode="regular", materials=(a, b))
    with pytest.raises(ValueError, match="当前"):
        release(pending, a)
    with pytest.raises(ValueError):
        begin(pending)
    with pytest.raises(ValueError):
        reproduce(pending, b)
    with pytest.raises(ValueError):
        request(pending, "新招", "", token="other", source="manual")
    with pytest.raises(ValueError):
        plan(pending, token="x", mode="focus", materials=(a, b))
    with pytest.raises(ValueError):
        discard_plan(pending, "unknown")
    assert discard_plan(pending, "job") == p


def test_declined_confirmation_cannot_consume_ore_or_cards():
    p = pair()
    pending = plan(p, token="job", mode="regular", materials=ids(p))
    with pytest.raises(ValueError):
        complete(pending, "stale", 0)
    for index in (-1, 3, True):
        with pytest.raises(ValueError):
            complete(pending, "job", index)
    for changes in ({"ore": 0}, {"cards": p.run.cards[:1]}):
        invalid = pending.model_copy(update={"run": pending.run.model_copy(update=changes)})
        with pytest.raises(ValueError):
            complete(invalid, "job", 0)
    assert pending.run.ore == p.run.ore
    good = complete(pending, "job", 1)
    with pytest.raises(ValueError, match="重复确认"):
        complete(good, "job", 2)
    result = good.run.cards[0]
    for changed in (bind(good, result.uid), release(good, result.uid), reproduce(good, result.uid)):
        with pytest.raises(ValueError):
            undo(changed, result.uid)
        assert changed.run.hourglasses == good.run.hourglasses


def test_receipts_and_illegal_inventory_actions_are_not_rewards():
    p = pair()
    a, b = ids(p)
    assert pin(p, a).run.pinned == a
    assert pin(p, None).run.pinned is None
    assert bind(bind(p, a), a) == p
    assert select(p, None) == p
    for fn in (bind, release, pin, favorite, take, select, reproduce):
        with pytest.raises(ValueError):
            fn(p, "unknown")
    with pytest.raises(ValueError):
        bind(bind(p, a), b)
    with pytest.raises(ValueError):
        finish(p)
    with pytest.raises(ValueError):
        pin(begin(p), b)
    with pytest.raises(ValueError):
        prepare(p, name="空招", orders=[])
    with pytest.raises(ValueError):
        prepare(p, name="冲突", orders=[{"when": "opening", "uid": b}], phrase="开场就小爪")


def test_repeated_offer_never_replaces_the_first_preview():
    p = pair()
    values = {"token": "w", "source": "external"}
    p = request(p, "映照", "", **values)
    assert request(p, "映照", "", **values) == p
    raw = Proposal(name="映照", element="水", effects=[{"kind": "reflect", "percent": 50}])
    with pytest.raises(ValueError):
        offer(p, "w", raw, origin="cloud")
    ready = offer(p, "w", raw, origin="external")
    assert offer(ready, "w", raw) == ready
    with pytest.raises(ValueError):
        offer(ready, "w", raw.model_copy(update={"element": "金"}))
    with pytest.raises(ValueError):
        request(ready, "换个名字", "", **values)
    assert ready.run.draft.raw == raw
