"""从有明确类型的候选得到可复验的规则及逐条调整说明。"""

from typing import Literal

from petforge_bridge.schema.limits import conflicts, score, strength
from petforge_bridge.schema.models import (
    BoostEffect,
    Dream,
    HealthCost,
    PointEffect,
    Proposal,
    Reflect,
    Rule,
    Timed,
    UseLimit,
)
from petforge_bridge.schema.profile import Quote

Concession = Literal["limit", "blood", "energy"]
_LIMITS = {
    "reflect": ("percent", 1, 100, Reflect),
    "dream": ("percent", 50, 350, Dream),
    "uses": ("count", 1, 3, UseLimit),
    "blood": ("percent", 5, 40, HealthCost),
    **{k: ("amount", 1, 5, BoostEffect) for k in ("attack", "defense", "speed", "energy", "focus")},
    **{k: ("turns", 1, 3, Timed) for k in ("sleep", "stun", "dodge")},
}
_POINTS = ("amount", 1, 45, PointEffect)


def _bound(item):
    if item.kind in ("alarm", "wake", "when"):
        return item, ()
    attr, floor, ceiling, model = _LIMITS.get(item.kind, _POINTS)
    before = getattr(item, attr)
    after = max(floor, min(ceiling, before))
    changes = () if before == after else (f"{item.kind} 超出范围，{before} → {after}",)
    return model.model_validate({**item.model_dump(), attr: after}), changes


def _cost(rule: Rule, kind: str):
    if kind == "energy":
        return rule.model_copy(update={"energy": 6})
    replacement = (
        UseLimit(kind="uses", count=1) if kind == "limit" else HealthCost(kind="blood", percent=30)
    )
    kept = tuple(c for c in rule.constraints if c.kind != replacement.kind)
    if kind == "blood" and any(c.kind == "blood" and c.percent > 30 for c in rule.constraints):
        return rule
    return rule.model_copy(update={"constraints": (*kept, replacement)})


def _reduce(rule: Rule):
    """逐点收小最贵且仍可收小的原语。降到下界仍超预算就拒绝。"""
    options = []
    for index, effect in enumerate(rule.effects):
        if effect.kind in ("alarm", "wake"):
            continue
        attr, floor, _, _ = _LIMITS.get(effect.kind, _POINTS)
        value = getattr(effect, attr)
        if value > floor:
            options.append((strength(effect), index, attr, value))
    if not options:
        raise ValueError("组合超过当前可承担的代价，请减少一种效果")
    _, index, attr, value = max(options)
    adjusted = rule.effects[index].model_copy(update={attr: value - 1})
    effects = (*rule.effects[:index], adjusted, *rule.effects[index + 1 :])
    return rule.model_copy(update={"effects": effects})


def assess(proposal: Proposal, concession: Concession = "limit") -> Quote:
    if concession not in ("limit", "blood", "energy"):
        raise ValueError("请选择限次、生命或能量")
    rows = tuple(_bound(e) for e in (*proposal.effects, *proposal.constraints))
    effects = tuple(e for e, _ in rows)
    n = len(proposal.effects)
    energy = max(1, min(6, proposal.energy))
    notes = tuple(t for _, items in rows for t in items)
    if energy != proposal.energy:
        notes += (f"能量受限，{proposal.energy} → {energy}",)
    rule = Rule(
        name=proposal.name,
        element=proposal.element,
        scope=proposal.scope,
        energy=energy,
        effects=effects[:n],
        constraints=effects[n:],
    )
    conflicts(rule)
    power, budget = score(rule)
    if power > budget and rule.scope == "battle":
        rule = _cost(rule, concession)
        text = {
            "blood": "支付至少 30% 最大生命",
            "limit": "每场限用一次",
            "energy": "消耗 6 点能量",
        }
        notes += (f"威力 {power} 超过预算 {budget}，改为" + text[concession],)
    before = rule.effects
    while True:
        power, budget = score(rule)
        if power <= budget:
            break
        rule = _reduce(rule)
    if before != rule.effects:
        notes += ("为满足单卡预算，降低了效果数值。可更换代价后重新比较。",)
    conflicts(rule)
    rare = power >= 25 or len(rule.effects) >= 3
    price = 1 + power // 10 + (n - 1) + (1 if rare else 0)
    return Quote(rule=rule, power=power, budget=budget, notes=notes, price=price, rare=rare)
