"""每次 advance 只推进一个独立行动。动画与倍率都不能回写规则时间。"""

from random import Random

from petforge_bridge.battle.availability import CONDITIONS, matches, reason
from petforge_bridge.battle.challenge import strike_power
from petforge_bridge.battle.control import restricted
from petforge_bridge.battle.effects import bonus, wake
from petforge_bridge.battle.elements import factor, scaled
from petforge_bridge.battle.engine import cast, receive
from petforge_bridge.battle.events import change, log
from petforge_bridge.content import WORLD
from petforge_bridge.schema.battle import Battle


def draw(b: Battle, turn: int):
    deck = [c.uid for c in b.cards if c.uid != b.pinned and c.rule.scope == "battle"]
    # 抽牌流与暴击流隔离。按位置抽取，不以随机生成的卡牌标识参与种子。
    rng = Random(f"draw:{b.seed}:{turn}")
    return tuple(rng.sample(deck, min(len(deck), WORLD["hand"])))


def enemy_power(b):
    raw = strike_power(b)
    return scaled(raw, b.foe.element, b.pet.element)


def dangerous(b):
    return bool(b.intent.threat and not b.stun and b.actor == "pet")


def _normal(b: Battle):
    crit = Random(f"crit:{b.seed}:{b.turn}").randrange(100) < b.pet.crit
    amount = max(1, b.pet.attack - b.foe.defense)
    value = scaled(amount * (2 if crit else 1), b.pet.element, b.foe.element)
    multiplier = factor(b.pet.element, b.foe.element)
    return change(
        b,
        "foe",
        "hp",
        -value,
        "basic",
        b.pet.name,
        text=f"{'暴击 · ' if crit else ''}普攻 {amount} × {multiplier}%",
    )


def _decide(b, held=()):
    available = tuple(
        c for c in b.cards if c.uid not in held and not reason(b, c) and not restricted(b, c)
    )
    pinned = next((c for c in available if c.uid == b.pinned), None)
    if pinned and not b.used.get(pinned.uid):
        return pinned.uid
    if dangerous(b):
        for c in available:
            if any(e.kind in ("guard", "dodge") for e in c.rule.effects):
                return c.uid
    for c in available:
        if any(e.kind in ("hit", "drain", "double") for e in c.rule.effects):
            return c.uid
    return "basic"


def _autopilot(b):
    if not b.lesson:
        return b, _decide(b)
    labels = {**CONDITIONS, "opening": "开场", "always": "随时"}
    held = tuple(o.uid for o in b.lesson.orders)
    for order in b.lesson.orders:
        card = next((c for c in b.cards if c.uid == order.uid), None)
        if not card:
            why = "缺少对应版本"
        elif not matches(b, order.when):
            why = "条件未到"
        else:
            why = reason(b, card) or restricted(b, card)
        message = f"v{b.lesson.version} · {labels[order.when]} → {order.label}"
        b = log(
            b,
            "skip" if why else "teach",
            b.lesson.name,
            uid=b.lesson.uid,
            text=message + (" · " + why if why else ""),
        )
        if not why:
            return b, order.uid
    fallback = b.lesson.fallback
    if b.control.takeover or b.control.mode == "manual":
        return b, "basic"
    return b, _decide(b, held) if fallback == "auto" else fallback


def _pet(b, command):
    if command == "auto":
        b, command = _autopilot(b)
    if b.asleep and command in ("auto", "wait", "basic"):
        return log(b, "rest", b.pet.name, target="pet", text="睡眠中，等待苏醒")
    chosen = command
    if chosen == "basic":
        return _normal(b)
    if chosen == "wait":
        return log(b, "wait", b.pet.name, target="pet", text="主动留手")
    return cast(b, chosen)


def _foe(b):
    if b.burn_ticks:
        source = next((e for e in reversed(b.events) if e.kind == "burn"), None)
        b = change(
            b,
            "foe",
            "hp",
            -b.burn,
            "burn_hit",
            source.source if source else "灼烧",
            source.uid if source else "",
            cause=source.seq if source else None,
            text="持续灼烧",
        )
        b = b.model_copy(update={"burn_ticks": b.burn_ticks - 1})
        if not b.foe.hp:
            return b
    if b.stun:
        return log(
            b.model_copy(update={"stun": b.stun - 1}),
            "stopped",
            b.foe.name,
            target="foe",
            text="晕眩，跳过行动",
        )
    multiplier = factor(b.foe.element, b.pet.element)
    b = log(b, "move", b.foe.name, target="pet", amount=enemy_power(b), text=b.intent.name)
    cause = len(b.events)
    for index in range(b.intent.hits):
        if not b.pet.hp or not b.foe.hp:
            break
        b = receive(
            b,
            enemy_power(b),
            source=b.intent.name,
            cause=cause,
            text=f"第 {index + 1}/{b.intent.hits} 击 · 五行 {multiplier}%",
        )
    return b


def _next(b):
    turn = b.turn + 1
    move = b.pattern[(turn - 1) % len(b.pattern)] if b.pattern else b.intent
    b = b.model_copy(update={"turn": turn, "hand": draw(b, turn), "intent": move})
    return change(
        b,
        "pet",
        "energy",
        WORLD["regen"] + bonus(b, "regen_bonus"),
        "regen",
        "回合回复",
        cap=WORLD["energyCap"],
    )


def _finish(b):
    victory = b.pet.hp > 0 and not b.foe.hp
    text = "击败对手" if victory else ("生命耗尽" if not b.pet.hp else "超过回合上限")
    winner = "pet" if victory else "foe"
    end = b.model_copy(update={"winner": winner, "actor": "end"})
    return log(end, "result", "战斗结算", target=winner, text=text)


def advance(b: Battle, command="auto", *, paused=False, speed=1) -> Battle:
    if paused:
        return b
    if b.actor == "end" or speed not in (1, 2, 3, 4):
        raise ValueError("战斗已经结束或倍率无效")
    if b.actor == "foe" and command != "auto":
        raise ValueError("本击已经开始，等待下一个己方行动")
    current = b.model_copy(update={"step": b.step + 1})
    updated = _pet(current, command) if b.actor == "pet" else _foe(current)
    if updated.asleep and b.actor == "foe":
        updated = (
            wake(updated)
            if updated.asleep == 1
            else updated.model_copy(update={"asleep": updated.asleep - 1})
        )
    next_actor = "pet" if b.actor == "foe" else "foe"
    if not updated.pet.hp or not updated.foe.hp:
        return _finish(updated)
    # 对手先手时，己方指挥窗口要预告下一个独立动作。
    if next_actor == "pet" and b.first == "foe" and b.pattern:
        updated = updated.model_copy(update={"intent": b.pattern[b.turn % len(b.pattern)]})
    if next_actor == b.first:
        if b.turn >= WORLD["roundLimit"]:
            return _finish(updated)
        updated = _next(updated)
    return updated.model_copy(update={"actor": next_actor})
