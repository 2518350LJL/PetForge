"""对主动技能的自动授权。临时接管不改变玩家保存的权限。"""

from petforge_bridge.battle.events import log
from petforge_bridge.schema.battle import Control


def restricted(b, card):
    control = b.control
    if control.takeover:
        return "已接管"
    if control.mode == "manual":
        return "仅手动"
    if card.uid in control.locked:
        return "锁牌留手"
    if control.mode == "allow" and card.uid not in control.allowed:
        return "未授权"
    if b.pet.energy - card.rule.energy < control.reserve:
        return "预留能量"
    return ""


def configure(b, **settings):
    control = Control.model_validate({**b.control.model_dump(), **settings})
    if {*control.allowed, *control.locked} - {c.uid for c in b.cards}:
        raise ValueError("只能设置已持有的战斗技能")
    if control == b.control:
        return b
    label = {"auto": "自动", "manual": "手动", "allow": "逐张授权"}[control.mode]
    if control.takeover:
        label = "接管"
    return log(
        b.model_copy(update={"control": control}),
        "control",
        "指挥",
        text=f"{label} · 预留 {control.reserve} 能量 · 锁定 {len(control.locked)} 张",
    )


def update_control(p, options: dict):
    r = p.run
    if r.phase != "battle" or not r.battle or r.battle.actor == "end":
        raise ValueError("战斗中才能改变出牌权")
    battle = configure(r.battle, **options)
    persistent = battle.control.model_copy(update={"takeover": False})
    return p.model_copy(
        update={"run": r.model_copy(update={"battle": battle, "control": persistent})}
    )
