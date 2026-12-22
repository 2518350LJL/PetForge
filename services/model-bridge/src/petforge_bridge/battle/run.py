"""遭遇、回合与局间交接。由本机服务提交整个结果。"""

from random import Random
from uuid import uuid4

from petforge_bridge.battle.challenge import opponent
from petforge_bridge.battle.deck import starter
from petforge_bridge.battle.elements import attributes
from petforge_bridge.battle.engine import equip
from petforge_bridge.battle.events import log
from petforge_bridge.battle.turns import advance, draw
from petforge_bridge.content import RELICS, REWARDS, WORLD
from petforge_bridge.meta.progress import bond_slots, improve
from petforge_bridge.meta.settlement import block, blueprint, finish
from petforge_bridge.meta.strategies import active
from petforge_bridge.meta.workbench import rune
from petforge_bridge.schema.battle import Fighter, Perk
from petforge_bridge.schema.expedition import choose
from petforge_bridge.schema.profile import Profile, Run

TUTORIAL = (
    "每回合回复 2 能量。观察敌人的下招，暂停后选择技能。",
    "击败敌人就能前进。金克木、木克土、土克水、水克火、火克金。",
    "捡到技能种子。给招式起个名字，试着改变伤害、护盾或触发时机。",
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


def equipment(run):
    held = tuple(
        Perk(uid=uid, **{k: RELICS[uid][k] for k in ("kind", "name", "value")})
        for uid in run.relics
    )
    extra = (rune(run.trial_rule),) if run.trial_rule else ()
    return (*tuple(Perk.model_validate(entry) for entry in REWARDS["innate"]), *held, *extra)


def bonuses(pet, perks):
    for e in perks:
        if e.kind == "health":
            pet = pet.model_copy(update={"max_hp": pet.max_hp + e.value, "hp": pet.hp + e.value})
        if e.kind == "start_guard":
            pet = pet.model_copy(update={"guard": pet.guard + e.value})
        if e.kind in {"defense", "attack", "crit", "speed"}:
            pet = pet.model_copy(update={e.kind: getattr(pet, e.kind) + e.value})
    return pet


def encounter(run: Run, lesson=None):
    enemy = foe_info(run.route[run.cleared])
    foe, pattern, level = opponent(run, enemy)
    pet, mods = attributes(Fighter(**WORLD["pet"]), run.cards)
    perks = equipment(run)
    pet = bonuses(pet, perks)
    first = "pet" if pet.speed >= foe.speed else "foe"
    cards = (*starter(), *(c for c in run.cards if c.rule.scope == "battle"))
    owned = {c.uid for c in cards}
    control = run.control.model_copy(
        update={
            "locked": tuple(key for key in run.control.locked if key in owned),
            "allowed": tuple(key for key in run.control.allowed if key in owned),
        }
    )
    b = equip(
        cards,
        control=control,
        lesson=lesson,
        pinned=run.pinned,
        seed=run.seed + run.cleared,
        pet=pet,
        foe=foe,
        pattern=pattern,
        level=level,
        innate=perks,
        intent=pattern[0],
        first=first,
        actor=first,
    )
    for m in perks:
        if m.kind in {"defense", "attack", "crit", "speed", "health", "start_guard"}:
            b = log(b, "relic", m.name, uid=m.uid, target="pet", amount=m.value, text=m.kind)
    for m in mods:
        b = log(b, "attribute", m.name, uid=m.uid, target="pet", amount=m.value, text=m.kind)
    if run.tutorial and not run.cleared:
        b = log(b, "guide", "初见", text=TUTORIAL[0])
    return b.model_copy(update={"hand": draw(b, 1)})


def begin(
    p: Profile, seed: int | None = None, length: int = 4, *, carry=None, difficulty=None, code=None
):
    run = p.run
    if run.phase == "ready":
        seed, difficulty, seed_text = choose(run, seed, difficulty, code)
        carried = p.signatures if carry is None else tuple(carry)
        if (
            set(carried) - set(p.signatures)
            or len(set(carried)) != len(carried)
            or len(carried) > bond_slots(p)
        ):
            raise ValueError("请从已绑定的本命技能中选择")
        cards = tuple(blueprint(p, k).card for k in carried)
        first = next((card.uid for card in cards if card.rule.scope == "battle"), None)
        run = Run(
            uid=uuid4().hex if run.uid == "first" else run.uid,
            seed=seed,
            difficulty=difficulty,
            seed_text=seed_text,
            length=length,
            route=route(seed, length),
            tutorial=not p.adventures,
            carried=carried,
            cards=cards,
            pinned=first,
            ore=run.ore,
        )
    elif run.phase != "camp":
        raise ValueError("当前无法出发")
    elif any(value is not None for value in (seed, code, difficulty, carry)):
        raise ValueError("本局已开始，难度和种子将在下次开局选择")
    if run.wish or run.draft or run.job:
        raise ValueError("先确认或取消铸造")
    if run.latest:
        run = run.model_copy(update={"latest": block(run, run.latest.product, "已经参战")})
    battle = encounter(run, active(p.model_copy(update={"run": run})))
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
            "trial_rule": None,
            "earned": (),
            "stars": (*r.stars, rank),
            "seeds": r.seeds + (2 if won else 0),
            "ore": r.ore + (WORLD["reward"] + rank if won else 0),
        }
    )
    updated = improve(p.model_copy(update={"run": run}), rank)
    return finish(updated) if end else updated
