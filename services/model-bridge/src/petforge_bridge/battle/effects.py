"""连锁只消费本次产生的事件。按事件顺序结算，区分再次入睡和重复播放。"""

from petforge_bridge.battle.events import change, log

# v1 原语按行为分组，卡牌、天赋和遗物组合时沿用同一条事件路径。
_LISTEN = {
    "sleep": {"sleep_guard", "alarm"},
    "wake": {"wake_hit", "wake_guard", "wake_heal", "dream", "sleep_again"},
    "break": {"break_back"},
    "reflect": {"echo_guard"},
}


def perks(b):
    return (*b.innate, *b.active)


def bonus(b, kind):
    return sum(e.value for e in perks(b) if e.kind == kind)


def _sleep(b, turns, name, uid, cause):
    state = b.model_copy(update={"asleep": turns, "dream_damage": 0, "awake_turn": 0})
    return log(state, "sleep", name, uid=uid, target="pet", amount=turns, cause=cause)


def _wake(b, name, uid, cause):
    damage = b.dream_damage
    next_pet_turn = b.turn + int(b.actor == "pet" or b.first == "pet")
    state = b.model_copy(update={"asleep": 0, "awake_turn": next_pet_turn, "dream_damage": 0})
    return log(
        state,
        "wake",
        name,
        uid=uid,
        target="pet",
        amount=damage,
        cause=cause,
        text=f"睡眠期间实际损失 {damage} 生命",
    )


def _dream(b, perk, signal):
    damage = signal.amount
    if not damage:
        return change(
            b,
            "pet",
            "hp",
            5,
            "dream_heal",
            perk.name,
            perk.uid,
            cap=b.pet.max_hp,
            cause=signal.seq,
            text="安睡未受伤，回复 5",
        )
    value = damage * perk.value // 100
    return change(
        b,
        "foe",
        "hp",
        -value,
        "dream_hit",
        perk.name,
        perk.uid,
        cause=signal.seq,
        text=f"睡中实扣 {damage} × {perk.value}%",
    )


def _one(b, p, signal):
    kind = p.kind
    if kind == "alarm":
        return _wake(b, p.name, p.uid, signal.seq) if b.asleep else b
    if kind == "sleep_again":
        return _sleep(b, p.value, p.name, p.uid, signal.seq) if not b.asleep else b
    if kind == "dream":
        return _dream(b, p, signal)
    if kind in ("wake_guard", "sleep_guard", "echo_guard"):
        return change(b, "pet", "guard", p.value, kind, p.name, p.uid, cause=signal.seq)
    if kind == "wake_heal":
        return change(
            b, "pet", "hp", p.value, "heal", p.name, p.uid, cause=signal.seq, cap=b.pet.max_hp
        )
    return change(b, "foe", "hp", -p.value, kind, p.name, p.uid, cause=signal.seq)


def react(b, signal):
    # 只检测会继续派生事件的分支。不同反伤来源各触发一次回盾，不因同名合并。
    queue = (signal,)
    seen = frozenset()
    while queue and b.pet.hp and b.foe.hp:
        current, queue = queue[0], queue[1:]
        state = (current.kind, b.pet.hp, b.pet.guard, b.foe.hp, b.asleep, b.dream_damage)
        if state in seen or len(seen) >= 64:
            return log(
                b,
                "stop",
                "规则保护",
                cause=current.seq,
                text="检测到重复状态或过长循环，停止本次连锁",
            )
        if current.kind in ("wake", "sleep"):
            seen = seen | {state}
        listen = _LISTEN.get(current.kind, ())
        for p in perks(b):
            if p.kind not in listen or not b.foe.hp:
                continue
            before = len(b.events)
            b = _one(b, p, current)
            if len(b.events) == before:
                continue
            event = b.events[-1]
            if event.kind in _LISTEN:
                queue = (*queue, event)
            if event.kind == "break_back" and event.amount:
                queue = (*queue, event.model_copy(update={"kind": "reflect"}))
    return b


def enter_sleep(b, turns, name, uid, cause=None):
    if b.asleep:
        return b
    b = _sleep(b, turns, name, uid, cause)
    return react(b, b.events[-1])


def wake(b, name=None, uid="", cause=None):
    if not b.asleep or not b.pet.hp:
        return b
    b = _wake(b, name or b.pet.name, uid, cause)
    return react(b, b.events[-1])


def after_hit(b, hit, broken):
    if broken:
        b = log(b, "break", hit.source, cause=hit.cause, target="pet", text="护盾被击破")
        b = react(b, b.events[-1])
    if not hit.amount:
        return b
    for p in b.active:
        if p.kind == "reflect" and b.foe.hp > 0:
            value = hit.amount * p.value // 100
            b = change(
                b,
                "foe",
                "hp",
                -value,
                "reflect",
                p.name,
                p.uid,
                text=f"实扣 {hit.amount} × {p.value}%",
                cause=hit.seq,
            )
            b = b.model_copy(update={"active": tuple(e for e in b.active if e != p)})
            if value:
                b = react(b, b.events[-1])
    return b
