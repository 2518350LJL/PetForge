"""营地临时试验。预演与实战用同一触发器，展示两种条件的机会成本。"""

from petforge_bridge.battle.effects import enter_sleep, wake
from petforge_bridge.battle.engine import equip, receive
from petforge_bridge.content import EXPEDITIONS
from petforge_bridge.schema.battle import Perk

LAB = EXPEDITIONS["lab"]


def rune(trigger):
    if trigger not in LAB:
        raise ValueError("请选择有效的触发词")
    spec = LAB[trigger]
    return Perk(uid="trial_rule", kind=spec["kind"], value=spec["value"], name=spec["name"])


def _demo(trigger):
    b = equip([], innate=(rune(trigger),))
    shielded = b.model_copy(update={"pet": b.pet.model_copy(update={"guard": 4})})
    broken = receive(shielded, 5)
    awake = wake(enter_sleep(b, 1, "入睡演练", "nap"))
    return {"break": b.foe.hp - broken.foe.hp, "wake": b.foe.hp - awake.foe.hp}


def compare(p):
    if p.run.phase != "camp":
        raise ValueError("只在战间开放")
    return {
        key: {"cost": spec["cost"], "damage": spec["value"], "outcomes": _demo(key)}
        for key, spec in LAB.items()
    }


def inscribe(p, trigger):
    r = p.run
    if r.phase != "camp" or r.trial_rule or r.wish or r.job:
        raise ValueError("需在空闲营地操作，每战只能选一次")
    if trigger not in LAB:
        raise ValueError("未知触发条件")
    cost = LAB[trigger]["cost"]
    if r.ore < cost:
        raise ValueError("铸料不足")
    run = r.model_copy(update={"trial_rule": trigger, "ore": r.ore - cost})
    return p.model_copy(update={"run": run})
