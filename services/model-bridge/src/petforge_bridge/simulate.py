"""无存档、无模型的游戏模拟。由正式服务的纯变换函数推进。"""

import argparse
import json
from collections import Counter
from random import Random

from petforge_bridge.battle.availability import reason
from petforge_bridge.battle.engine import equip
from petforge_bridge.battle.run import begin, collect, foe_info, step
from petforge_bridge.battle.turns import advance
from petforge_bridge.compiler.api import confirm
from petforge_bridge.compiler.balance import assess
from petforge_bridge.compiler.routes import forge
from petforge_bridge.content import WORLD
from petforge_bridge.meta.progress import take
from petforge_bridge.schema.battle import Fighter, Move
from petforge_bridge.schema.models import Card, Proposal
from petforge_bridge.schema.profile import Profile

PRIORITY = {
    "dream": ("pillow", "fruit", "tea", "gong", "claw", "meteor", "plate", "thorn"),
    "guard": ("thorn", "needle", "plate", "tea", "shell", "bed", "fruit", "puff"),
    "alarm": ("clock", "gong", "shell", "tea", "pillow", "puff", "plate", "fruit"),
    "auto": ("meteor", "plate", "claw", "fruit", "bed", "thorn"),
}


def _obtain(p, source, name, token, **options):
    staged = forge(p, source=source, name=name, token=token, **options)
    return confirm(staged, token)


def _counter(p):
    target = foe_info(p.run.route[p.run.cleared])["element"]
    return next(k for k, v in WORLD["cycle"].items() if v == target)


def construct(p, style):
    # 只看当时营地已经亮出的奖励与下一位敌人。
    r = p.run
    chosen = next((k for k in PRIORITY[style] if k in r.offers), r.offers[0])
    p = take(p, chosen)
    if style == "guard" and r.cleared == 1:
        return _obtain(
            p,
            "manual",
            "荆棘被单",
            "guard",
            manual={
                "name": "荆棘被单",
                "energy": 4,
                "element": "土",
                "effects": [
                    {"kind": "guard", "amount": 4},
                    {"kind": "break_back", "amount": 10},
                    {"kind": "echo_guard", "amount": 5},
                ],
            },
        )
    if style == "alarm" and r.cleared == 1:
        return _obtain(
            p,
            "manual",
            "起床铃",
            "ring",
            manual={
                "name": "起床铃",
                "energy": 3,
                "element": "金",
                "effects": [{"kind": "wake_hit", "amount": 12}, {"kind": "sleep", "turns": 1}],
            },
        )
    if style in ("dream", "auto") and r.cleared == 1:
        return _obtain(p, "template", "雷爪", "a", index=7, element=_counter(p))
    if style == "dream" and r.cleared == 2 and "dream" in p.unlocked:
        return _obtain(
            p,
            "manual",
            "起床气",
            "sleep",
            manual={
                "name": "起床气",
                "energy": 3,
                "element": "火",
                "effects": [{"kind": "dream", "percent": 220}, {"kind": "sleep", "turns": 1}],
            },
        )
    if (
        style == "alarm"
        and r.cleared == 3
        and "alarm" in p.unlocked
        and "clock" not in p.run.relics
    ):
        return _obtain(
            p,
            "manual",
            "抢跑",
            "clock",
            manual={
                "name": "抢跑",
                "element": "土",
                "energy": 2,
                "effects": [{"kind": "alarm"}, {"kind": "wake_guard", "amount": 8}],
            },
        )
    return p


def policy(b, style):
    if b.actor != "pet" or style == "auto":
        return "auto"
    legal = [c for c in b.cards if not reason(b, c)]
    kinds = {e.kind for e in (*b.innate, *b.active)}

    def find(kind):
        return next((c.uid for c in legal if any(e.kind == kind for e in c.rule.effects)), None)

    if style == "guard":
        # 回盾遗物并不提供破盾反击。薄盾也应留给敌人打破，避免一直补成厚盾。
        if "break_back" not in kinds and find("break_back"):
            return find("break_back")
        if "echo_guard" not in kinds and find("echo_guard"):
            return find("echo_guard")
        if b.pet.guard > 0 and "break_back" in kinds:
            return "wait"
        return find("guard") or "wait"
    if style == "alarm":
        if "alarm" not in kinds and find("alarm"):
            return find("alarm")
        if "wake_hit" not in kinds and find("wake_hit"):
            return find("wake_hit")
        if "nap" in {c.uid for c in legal}:
            return "nap"
        return find("sleep") or "basic"
    if "dream" not in kinds and find("dream"):
        return find("dream")
    if "dream" in kinds and (b.intent.threat or b.pet.hp < 22):
        return find("sleep") or "basic"
    if b.pinned in {c.uid for c in legal} and not b.used.get(b.pinned):
        return b.pinned
    return "basic"


def _fight(initial, style, verify):
    p = initial
    for _ in range(WORLD["roundLimit"] * 2):
        b = p.run.battle
        if b.actor == "end":
            break
        cmd = "auto" if not p.run.cleared else policy(b, style)
        result = step(p, cmd)
        if verify:
            frozen = step(p, cmd, paused=True)
            if (
                frozen != p
                or step(frozen, cmd, speed=4) != result
                or step(p, cmd, speed=2) != result
            ):
                raise AssertionError(f"回放分歧 {p.run.seed} {b.step}")
        p = result
    if not p.run.battle.winner:
        raise AssertionError("回合未终止")
    return collect(p)


def campaign(seed, style, *, until=4, verify=False, difficulty="calm"):
    p = begin(Profile(), seed, difficulty=difficulty)
    while True:
        p = _fight(p, style, verify)
        if p.run.phase == "end" or p.run.cleared == until:
            return p
        p = begin(construct(p, style))


def causal_depth(events):
    # 每条记录引用的是同一战内的本次或前序行动，不能用单步事件总数代替因果链长度。
    def depth(event):
        length = 1
        while event.cause:
            if not 1 <= event.cause < event.seq:
                raise AssertionError("战报因果顺序错误")
            event = events[event.cause - 1]
            length += 1
        return length

    return max(map(depth, events), default=0)


def stats(b):
    events = b.events
    costs = [e for e in events if e.kind == "cast"]
    damage = sum(e.amount for e in events if e.kind == "damage")
    combos = [e for e in events if e.kind in ("echo_guard", "dream_hit", "wake_hit", "break_back")]
    maximum = max(Counter(e.step for e in events).values(), default=0)
    if any(e.kind == "stop" for e in events) or any(e.cause and e.cause >= e.seq for e in events):
        raise AssertionError("异常事件链")
    if any(not (0 <= e.after) for e in events if e.after is not None):
        raise AssertionError("属性越界")
    return {
        "foe": b.foe.name,
        "result": b.winner,
        "turns": b.turn,
        "hp": b.pet.hp,
        "foe_hp": b.foe.hp,
        "energy": sum(e.amount for e in costs),
        "peak_events": maximum,
        "causal_depth": causal_depth(events),
        "actions": b.step,
        "combo": combos[0].kind if combos else "",
        "damage": damage,
        "two_rules": len({e.uid for e in events if e.kind == "armed"}) >= 2,
    }


def trial(seed, style, verify=False, difficulty="calm"):
    p = campaign(seed, style, verify=verify, difficulty=difficulty)
    r = p.run
    rounds = [stats(b) for b in r.reports]
    spent = sum(h.quote.price for h in p.history if h.status == "confirmed")
    return {
        "seed": seed,
        "style": style,
        "difficulty": difficulty,
        "verified": verify,
        "fights": len(rounds),
        "victory": int(r.battle.winner == "pet"),
        "rounds": rounds,
        "badges": p.achievements,
        "ore": spent,
        "carry": p.carry,
        "combo": next((i + 1 for i, b in enumerate(rounds) if b["combo"]), None),
        "two_rules": next((i + 1 for i, b in enumerate(rounds) if b["two_rules"]), None),
    }


def stress(seed):
    rng = Random(seed)
    effects = []
    pool = (
        "guard",
        "attack",
        "hit",
        "reflect",
        "dodge",
        "stun",
        "wake_guard",
        "alarm",
        "sleep",
        "dream",
        "break_back",
        "echo_guard",
        "sleep_guard",
        "wake_hit",
        "drain",
        "double",
        "burn",
        "heal",
    )
    for i, kind in enumerate(rng.sample(pool, 6)):
        field = (
            "turns"
            if kind in ("sleep", "dodge", "stun")
            else "percent"
            if kind in ("reflect", "dream")
            else "amount"
        )
        data = {} if kind == "alarm" else {field: rng.choice([-999, 0, 1, 5, 12, 50, 999])}
        raw = Proposal(
            name=f"边界{i}",
            element=rng.choice(list(WORLD["cycle"])),
            energy=rng.randrange(-2, 11),
            effects=[{"kind": kind, **data}],
        )
        effects.append(Card(uid=f"c{i}", source="manual", version=1, rule=assess(raw).rule))
    enemy = Fighter(
        name="试炼", attack=rng.randint(1, 25), defense=rng.randint(0, 8), hp=140, max_hp=140
    )
    move = Move(name="连击", hits=rng.randrange(1, 5), threat=True)
    b = equip(effects, seed=seed, foe=enemy, intent=move)
    while not b.winner:
        cmds = [c.uid for c in b.cards if not reason(b, c)] if b.actor == "pet" else []
        b = advance(b, rng.choice(cmds) if cmds else "auto")
        if b.step > WORLD["roundLimit"] * 2:
            raise AssertionError("超出行动上限")
    return {**stats(b), "seed": seed}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kind", choices=["regression", "balance", "stress"], default="regression")
    parser.add_argument(
        "--difficulty", choices=("calm", "normal", "hard", "nightmare"), default="calm"
    )
    parser.add_argument("--count", type=int, default=100)
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--style", choices=tuple(PRIORITY))
    args = parser.parse_args()
    if not 1 <= args.count <= 100000:
        parser.error("样本量范围 1～100000")
    for i in range(args.count):
        seed = i + args.start
        style = args.style or tuple(PRIORITY)[i % len(PRIORITY)]
        row = (
            stress(seed)
            if args.kind == "stress"
            else trial(seed, style, args.kind == "regression", args.difficulty)
        )
        print(json.dumps(row, ensure_ascii=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
