"""遭遇、回合与局间交接。由本机服务提交整个结果。"""

from random import Random
from uuid import uuid4

from petforge_bridge.battle.elements import attributes
from petforge_bridge.battle.engine import equip
from petforge_bridge.battle.events import log
from petforge_bridge.battle.turns import advance, draw
from petforge_bridge.content import WORLD
from petforge_bridge.schema.battle import Fighter, Move
from petforge_bridge.schema.models import Card, Rule
from petforge_bridge.schema.profile import Profile, Run

TUTORIAL = (
    "每回合回复 2 能量。观察敌人的下招，暂停后选择技能。",
    "击败敌人就能前进。金克木、木克土、土克水、水克火、火克金。",
    "捡到技能种子。给招式起个名字，试着改变伤害、护盾或触发时机。",
)


def starter():
    def base(uid, name, element, cost, effects):
        return Card(
            uid=uid,
            version=1,
            source="base",
            rule=Rule(
                name=name,
                element=element,
                energy=cost,
                effects=effects,
                scope="battle",
                constraints=(),
            ),
        )

    return (
        base("pounce", "飞扑", "木", 2, [{"kind": "hit", "amount": 12}]),
        base("wall", "铁壁", "金", 2, [{"kind": "guard", "amount": 11}]),
        base(
            "nap", "赖床", "水", 1, [{"kind": "guard", "amount": 4}, {"kind": "sleep", "turns": 1}]
        ),
    )


def route(seed: int, length: int):
    rng = Random(f"route:{seed}")
    pool = WORLD["enemies"]
    return (
        pool[0]["key"],
        *(e["key"] for e in rng.sample(pool[1:], length - 2)),
        rng.choice(WORLD["bosses"])["key"],
    )


def foe_info(key):
    return next(e for e in (*WORLD["enemies"], *WORLD["bosses"]) if e["key"] == key)


def stars(hp: int, max_hp: int, turn: int):
    if not hp:
        return 0
    for i, band in enumerate(WORLD["stars"]):
        if hp * 100 >= band["hp"] * max_hp and turn <= band["turns"]:
            return 3 - i
    return 1


def encounter(run: Run):
    enemy = foe_info(run.route[run.cleared])
    foe = Fighter(
        **{k: v for k, v in enemy.items() if k not in ("key", "moves")}, max_hp=enemy["hp"]
    )
    pet, mods = attributes(Fighter(**WORLD["pet"]), run.cards)
    pattern = tuple(Move.model_validate(m) for m in enemy["moves"])
    first = "pet" if pet.speed >= foe.speed else "foe"
    cards = (*starter(), *(c for c in run.cards if c.rule.scope == "battle"))
    b = equip(
        cards,
        control=run.control,
        pinned=run.pinned,
        seed=run.seed + run.cleared,
        pet=pet,
        foe=foe,
        pattern=pattern,
        intent=pattern[0],
        first=first,
        actor=first,
    )
    for m in mods:
        b = log(b, "attribute", m.name, uid=m.uid, target="pet", amount=m.value, text=m.kind)
    if run.tutorial and not run.cleared:
        b = log(b, "guide", "初见", text=TUTORIAL[0])
    return b.model_copy(update={"hand": draw(b, 1)})


def begin(p: Profile, seed: int | None = None, length: int = 4):
    run = p.run
    if run.phase == "ready":
        seed = seed if seed is not None else int(uuid4().hex[:8], 16)
        run = Run(
            uid=uuid4().hex, seed=seed, length=length, route=route(seed, length), tutorial=True
        )
    elif run.phase != "camp":
        raise ValueError("当前无法出发")
    if run.wish or run.draft:
        raise ValueError("先确认或取消铸造")
    battle = encounter(run)
    return p.model_copy(
        update={"run": run.model_copy(update={"phase": "battle", "battle": battle})}
    )


def step(p: Profile, command="auto", *, paused=False, speed=1):
    run = p.run
    if run.phase != "battle" or not run.battle:
        raise ValueError("尚未进入战斗")
    b = advance(run.battle, command, paused=paused, speed=speed)
    if run.tutorial and not run.cleared and b.turn >= 6 and b.actor == "pet":
        # 教学允许一直留手，六回合后陪练主动认输。
        b = log(
            b.model_copy(update={"actor": "end", "winner": "pet"}),
            "result",
            "陪练",
            text="教学完成，陪练认输",
            target="pet",
        )
    return p.model_copy(update={"run": run.model_copy(update={"battle": b})})


def collect(p: Profile):
    r = p.run
    b = r.battle
    if r.phase != "battle" or not b or not b.winner:
        raise ValueError("本场尚未结束或奖励已领取")
    won = b.winner == "pet"
    count = r.cleared + int(won)
    end = not won or count >= r.length
    rank = stars(b.pet.hp, b.pet.max_hp, b.turn) if won else 0
    run = r.model_copy(
        update={
            "phase": "end" if end else "camp",
            "cleared": count,
            "reports": (*r.reports, b),
            "stars": (*r.stars, rank),
            "seeds": r.seeds + (2 if won else 0),
            "ore": r.ore + (WORLD["reward"] + rank if won else 0),
        }
    )
    return p.model_copy(update={"run": run})
