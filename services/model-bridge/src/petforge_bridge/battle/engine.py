"""纯数据转换。每一段伤害先扣盾，再依据实际损失决定后续事件。"""

from petforge_bridge.battle.availability import reason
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
            damage = scaled(effect.amount, card.rule.element, b.foe.element)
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
                text=f"{effect.amount} × {multiplier}% · {card.rule.element}对{b.foe.element}{cap}",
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
        return log(
            b.model_copy(update={"asleep": effect.turns, "dream_damage": 0}),
            "sleep",
            name,
            uid=uid,
            target="pet",
            amount=effect.turns,
            cause=cause,
        )
    if kind == "wake":
        return log(
            b.model_copy(update={"asleep": 0}), "wake", name, uid=uid, target="pet", cause=cause
        )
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
    for effect in rule.effects:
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
    if not hit.amount:
        return b
    for perk in tuple(b.active):
        if perk.kind == "reflect" and b.foe.hp > 0:
            value = hit.amount * perk.value // 100
            b = change(
                b,
                "foe",
                "hp",
                -value,
                "reflect",
                perk.name,
                perk.uid,
                text=f"实扣 {hit.amount} × {perk.value}%",
                cause=hit.seq,
            )
            b = b.model_copy(update={"active": tuple(p for p in b.active if p != perk)})
    return b
