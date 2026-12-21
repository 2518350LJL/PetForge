"""v1 单卡预算。只计算这一张卡的效果，组合收益由战斗事件决定。"""

from math import ceil


def strength(effect) -> int:
    kind = effect.kind
    if kind == "dream":
        return 3 + ceil(effect.percent / 30)
    if kind == "reflect":
        return ceil(effect.percent / 6)
    if kind in ("sleep", "stun", "dodge"):
        return effect.turns * {"sleep": 2, "stun": 10, "dodge": 8}[kind]
    if kind in ("alarm", "wake"):
        return 3
    weight = {
        "double": 2,
        "burn": 2,
        "drain": 1.5,
        "attack": 3,
        "defense": 3,
        "speed": 1,
        "energy": 3,
        "focus": 2,
        "echo_guard": 1.2,
        "heal": 1.25,
        "sleep_guard": 1.2,
    }.get(kind, 1)
    return ceil(effect.amount * weight)


def score(rule) -> tuple[int, int]:
    power = sum(strength(effect) for effect in rule.effects)
    if rule.scope == "run":
        return power, 12  # 只靠构筑占位，不能给永续加成虚构施放代价。
    budget = 4 + 4 * rule.energy
    for cost in rule.constraints:
        if cost.kind == "uses":
            budget += {1: 14, 2: 8, 3: 4}[cost.count]
        elif cost.kind == "blood":
            budget += cost.percent // 2
        else:
            budget += 4 if cost.condition in ("awake", "full") else 7
    return power, budget


def conflicts(rule):
    kinds = [effect.kind for effect in rule.effects]
    costs = [cost.kind for cost in rule.constraints]
    if len(kinds) != len(set(kinds)) or len(costs) != len(set(costs)):
        raise ValueError("重复的效果或约束，请合并数值")
    if "sleep" in kinds and "wake" in kinds:
        raise ValueError("同时强制入睡和唤醒会冲突，请选定一个动作")
    if rule.scope == "run" and (not set(kinds) <= {"attack", "defense", "speed", "focus"} or costs):
        raise ValueError("整局属性仅支持攻、防、速度、暴击，不可附加施放条件")
    if "energy" in kinds and "uses" not in costs:
        amount = next(e.amount for e in rule.effects if e.kind == "energy")
        if amount >= rule.energy:
            raise ValueError("能量回流必须设置限次，避免自我供能")
    for cost in rule.constraints:
        if cost.kind == "when" and cost.condition == "asleep" and "wake" not in kinds:
            raise ValueError("睡眠中无法主动出牌，请为这招加入唤醒效果或更换条件")


def verify(rule):
    conflicts(rule)
    power, budget = score(rule)
    if power > budget:
        raise ValueError("威力超过本卡可承受的代价，请增加条件或限次")
    return rule
