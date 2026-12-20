"""五行与属性来源。移除属性卡后从基础面板重新计算。"""

from petforge_bridge.content import WORLD
from petforge_bridge.schema.battle import Perk


def factor(attack, defense):
    if WORLD["cycle"][attack] == defense:
        return WORLD["advantage"]
    if WORLD["cycle"][defense] == attack:
        return WORLD["disadvantage"]
    return WORLD["neutral"]


def scaled(value, attack, defense):
    return max(1, (value * factor(attack, defense) + 50) // 100) if value else 0


def attributes(pet, cards):
    sources = tuple(
        Perk(
            kind="crit" if e.kind == "focus" else e.kind,
            value=e.amount,
            name=c.rule.name,
            uid=c.uid,
        )
        for c in cards
        if c.rule.scope == "run"
        for e in c.rule.effects
    )
    result = pet
    for effect in sources:
        updated = getattr(result, effect.kind) + effect.value
        result = result.model_copy(update={effect.kind: updated})
    return result, sources
