"""自动与手动共用基础判定。额外权限只限制自动出牌。"""

from petforge_bridge.schema.battle import Battle
from petforge_bridge.schema.models import Card

CONDITIONS = {
    "threat": "敌人预告重击",
    "low": "生命不超过三成",
    "full": "敌方满血",
    "shielded": "身上有盾",
    "asleep": "正在睡觉",
    "awake": "清醒时",
    "third": "每三回合",
    "woke": "刚刚苏醒",
}


def matches(b: Battle, condition: str) -> bool:
    return {
        "threat": b.intent.threat,
        "low": b.pet.hp * 10 <= 3 * b.pet.max_hp,
        "full": b.foe.hp == b.foe.max_hp,
        "shielded": b.pet.guard > 0,
        "asleep": b.asleep > 0,
        "awake": not b.asleep,
        "third": b.turn % 3 == 0,
        "woke": b.turn == b.awake_turn,
        "always": True,
        "opening": b.turn == 1,
    }.get(condition, False)


def reason(b: Battle, card: Card) -> str:
    rule = card.rule
    if b.actor != "pet" or not b.pet.hp or not b.foe.hp:
        return "等待下一次己方行动"
    if rule.scope == "run":
        return "整局属性，无需出牌"
    if card.uid != b.pinned and card.uid not in b.hand:
        return "还未抽到"
    if b.asleep and not any(e.kind == "wake" for e in rule.effects):
        return "正在睡觉，只有唤醒牌可用"
    for cost in rule.constraints:
        if cost.kind == "uses" and b.used.get(card.uid, 0) >= cost.count:
            return "本场次数已耗尽"
        if cost.kind == "blood" and b.pet.hp <= (b.pet.max_hp * cost.percent + 99) // 100:
            return "生命不足以支付代价"
        if cost.kind == "when" and not matches(b, cost.condition):
            return "条件未满足 · " + CONDITIONS[cost.condition]
    if b.pet.energy < rule.energy:
        return "能量不足"
    return ""
