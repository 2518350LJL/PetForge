"""纯数据转换。每一段伤害先扣盾，再依据实际损失决定后续事件。"""

from petforge_bridge.battle.availability import reason
from petforge_bridge.battle.effects import after_hit, bonus, enter_sleep, wake
from petforge_bridge.battle.elements import factor, scaled
from petforge_bridge.battle.events import change, log
from petforge_bridge.schema.battle import Battle, Perk
from petforge_bridge.schema.models import Card


def equip(cards, **kwargs) -> Battle:
    if any(not isinstance(c, Card) for c in cards):
        raise ValueError("只能装备已确认成品")
    checked = tuple(Card.model_validate(c.model_dump(warnings=False)) for c in cards)
    if len({c.uid for c in checked}) != len(checked):
        raise ValueError("重复装备了同一实例")
    options = {"hand": tuple(c.uid for c in checked), **kwargs}
    return Battle(cards=checked, **options)


def _apply_effect(b, card, effect, cause):
    name, uid = card.rule.name, card.uid
    kind = effect.kind
    if kind in ("attack", "defense", "speed", "focus", "guard", "energy", "heal"):
        attr = {"focus": "crit", "heal": "hp"}.get(kind, kind)
        cap = {"energy": 10, "hp": b.pet.max_hp, "crit": 100}.get(attr)
        return change(b, "pet", attr, effect.amount, kind, name, uid, cause=cause, cap=cap)
    if kind in ("hit", "drain", "double"):
        if not b.foe.hp:
            return b
        for _ in range(2 if kind == "double" else 1):
            if not b.foe.hp:
                break
            amount = effect.amount + bonus(b, "hit_bonus")
            damage = scaled(amount, card.rule.element, b.foe.element)
            multiplier = factor(card.rule.element, b.foe.element)
            cap = f" · 剩余生命 {b.foe.hp}，按实扣记录" if damage > b.foe.hp else ""
            b = change(
                b,
                "foe",
                "hp",
                -damage,
                "hit",
                name,
                uid,
                cause=cause,
                text=f"{amount} × {multiplier}% · {card.rule.element}对{b.foe.element}{cap}",
            )
        if kind == "drain":
            b = change(
                b,
                "pet",
                "hp",
                b.events[-1].amount // 2,
                "heal",
                name,
                uid,
                cause=len(b.events),
                cap=b.pet.max_hp,
            )
        return b
    if kind in ("stun", "dodge", "burn"):
        value = effect.amount if kind == "burn" else effect.turns
        if kind == "burn":
            b = b.model_copy(update={"burn_ticks": 2})
        return log(
            b.model_copy(update={kind: value}),
            kind,
            name,
            uid=uid,
            amount=value,
            target="pet" if kind == "dodge" else "foe",
            cause=cause,
        )
    value = getattr(effect, "percent", getattr(effect, "amount", 1))
    perk = Perk(kind=kind, value=value, uid=uid, name=name)
    if kind == "sleep":
        return enter_sleep(b, effect.turns, name, uid, cause)
    if kind == "wake":
        return wake(b, name, uid, cause)
    active = tuple(p for p in b.active if (p.kind, p.uid) != (kind, uid))
    return log(
        b.model_copy(update={"active": (*active, perk)}),
        "armed",
        name,
        uid=uid,
        target="pet",
        text=kind,
        amount=value,
        cause=cause,
    )


def cast(b: Battle, uid: str) -> Battle:
    card = next((c for c in b.cards if c.uid == uid), None)
    if card is None:
        raise ValueError("没有此技能")
    rule = card.rule
    why = reason(b, card)
    if why:
        raise ValueError(why)
    uses = b.used.get(uid, 0)
    paid = change(b, "pet", "energy", -rule.energy, "cast", rule.name, uid)
    cause = len(paid.events)
    result = paid.model_copy(update={"used": {**b.used, uid: uses + 1}})
    for cost in rule.constraints:
        if cost.kind == "blood":
            price = (b.pet.max_hp * cost.percent + 99) // 100
            result = change(result, "pet", "hp", -price, "cost", rule.name, uid, cause=cause)
    # 同一张卡先挂被动，再触发入睡，避免编辑顺序无意禁用效果。
    delayed = {"sleep", "wake"}
    for effect in sorted(rule.effects, key=lambda e: e.kind in delayed):
        result = _apply_effect(result, card, effect, cause)
    return result


def receive(b: Battle, amount: int, *, source=None, text="", cause=None) -> Battle:
    if type(amount) is not int or amount < 0:
        raise ValueError("伤害必须为非负整数")
    source = source or b.foe.name
    if b.dodge:
        evaded = b.model_copy(update={"dodge": b.dodge - 1})
        return log(evaded, "evade", source, target="pet", amount=amount, cause=cause)
    absorbed = min(amount, b.pet.guard)
    if absorbed:
        b = change(b, "pet", "guard", -absorbed, "absorb", source, text=text, cause=cause)
        cause = len(b.events)
    b = change(b, "pet", "hp", absorbed - amount, "damage", source, text=text, cause=cause)
    hit = b.events[-1]
    if hit.amount and b.asleep:
        b = b.model_copy(update={"dream_damage": b.dream_damage + hit.amount})
    return after_hit(b, hit, absorbed > 0 and b.pet.guard == 0)
