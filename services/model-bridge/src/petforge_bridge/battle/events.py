"""引擎唯一的有序事件出口。每一次变更关联前序事件和真实数值。"""

from petforge_bridge.schema.battle import Battle, Event


def log(
    b: Battle,
    kind: str,
    source: str,
    *,
    uid="",
    target="battle",
    amount=0,
    before=None,
    after=None,
    text="",
    cause=None,
) -> Battle:
    event = Event(
        seq=len(b.events) + 1,
        turn=b.turn,
        step=b.step,
        kind=kind,
        source=source,
        uid=uid,
        target=target,
        amount=amount,
        before=before,
        after=after,
        text=text,
        cause=cause,
    )
    return b.model_copy(update={"events": (*b.events, event)})


def change(b, target, attr, delta, kind, source, uid="", *, text="", cause=None, cap=None):
    fighter = getattr(b, target)
    before = getattr(fighter, attr)
    after = max(0, before + delta)
    if cap is not None:
        after = min(after, cap)
    new = fighter.model_copy(update={attr: after})
    updated = b.model_copy(update={target: new})
    return log(
        updated,
        kind,
        source,
        uid=uid,
        target=target,
        amount=abs(after - before),
        before=before,
        after=after,
        text=text,
        cause=cause,
    )
