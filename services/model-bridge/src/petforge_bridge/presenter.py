"""只提供玩家能看到的信息。未知抽牌、未来种子和隐藏结果不送到前端。"""

from petforge_bridge.battle.availability import reason
from petforge_bridge.battle.challenge import fury
from petforge_bridge.battle.control import restricted
from petforge_bridge.battle.elements import attributes
from petforge_bridge.battle.run import foe_info
from petforge_bridge.battle.turns import advance, dangerous, enemy_power
from petforge_bridge.compiler.fallback import templates
from petforge_bridge.content import BADGES, RELICS, REWARDS, WORLD
from petforge_bridge.meta.progress import bond_slots, snapshot
from petforge_bridge.meta.strategies import active, available
from petforge_bridge.meta.workbench import compare
from petforge_bridge.schema.battle import Fighter
from petforge_bridge.schema.expedition import describe


def preview(profile, uid):
    b = profile.run.battle
    if profile.run.phase != "battle" or not b or not any(c.uid == uid for c in b.cards):
        raise ValueError("请选择战场上已有的技能")
    after = advance(b, uid)
    return {
        "cost": next(e.amount for e in after.events[len(b.events) :] if e.kind == "cast"),
        "hp": after.pet.hp - b.pet.hp,
        "guard": after.pet.guard - b.pet.guard,
        "damage": b.foe.hp - after.foe.hp,
        "energy": after.pet.energy,
        "effects": [
            e.model_dump(mode="json", include={"kind", "amount", "target", "text"})
            for e in after.events[len(b.events) :]
            if e.kind not in ("regen", "result", "draw")
        ],
    }


def battle_view(b):
    value = b.model_dump(
        mode="json",
        include={
            "pet",
            "foe",
            "turn",
            "step",
            "actor",
            "control",
            "intent",
            "pinned",
            "hand",
            "events",
            "active",
            "used",
            "asleep",
            "dream_damage",
            "awake_turn",
            "dodge",
            "stun",
            "burn",
            "burn_ticks",
            "winner",
            "innate",
        },
    )
    cards = [
        {**c.model_dump(mode="json"), "reason": reason(b, c), "restricted": restricted(b, c)}
        for c in b.cards
    ]
    upcoming = (
        b.model_copy(update={"turn": b.turn + 1}) if b.first == "foe" and b.actor == "pet" else b
    )
    return {
        **value,
        "cards": cards,
        "incoming": enemy_power(upcoming),
        "fury": fury(upcoming),
        "danger": dangerous(b),
    }


def job_view(job):
    if not job:
        return None
    details = job.model_dump(mode="json", include={"token", "mode", "materials", "price"})
    return (
        details
        if job.mode == "chaos"
        else {**details, "choices": [q.model_dump(mode="json") for q in job.choices]}
    )


def present(profile):
    r = profile.run
    n = r.cleared if r.phase != "end" else len(r.reports) - 1
    enemy = foe_info(r.route[n]) if r.route else None
    run = r.model_dump(
        mode="json",
        include={
            "length",
            "phase",
            "creations",
            "cleared",
            "cards",
            "carried",
            "pinned",
            "trial_rule",
            "ore",
            "seeds",
            "relics",
            "hourglasses",
            "draft",
            "wish",
            "stars",
            "tutorial",
            "offers",
            "balance",
            "earned",
            "unlocked_now",
            "copies",
        },
    )
    progress = snapshot(profile).model_dump(mode="json")
    panel, refs = attributes(Fighter(**WORLD["pet"]), r.cards)
    lesson = active(profile)
    latest = r.latest.model_dump(include={"product", "blocked"}) if r.latest else None
    reports = [
        {"name": v.foe.name, "turn": v.turn, "hp": v.pet.hp, "winner": v.winner} for v in r.reports
    ]
    unlocks = {k: max(0, v - profile.xp) for k, v in REWARDS["unlockAt"].items()}
    hero = profile.model_dump(
        mode="json",
        include={
            "xp",
            "wins",
            "adventures",
            "memory",
            "personality",
            "carry",
            "achievements",
            "discoveries",
            "favorites",
            "lessons",
            "active_lesson",
            "phrases",
            "signatures",
            "free_signatures",
            "ideas",
        },
    )
    return {
        "revision": profile.revision,
        "run": run,
        "progress": progress,
        "expedition": describe(r),
        "lab": compare(profile) if r.phase == "camp" else None,
        "job": job_view(r.job),
        "latest": latest,
        "reports": reports,
        "hero": hero,
        "starter": [c.model_dump(mode="json") for c in available(profile) if c.source == "base"],
        "lesson": lesson.model_dump(mode="json") if lesson else None,
        "attributes": panel.model_dump(),
        "mods": [v.model_dump() for v in refs],
        "unlocks": unlocks,
        "bond_slots": bond_slots(profile),
        "rules": {
            "carry": WORLD["carryPercent"],
            "cap": WORLD["carryCap"],
            "slotAt": REWARDS["slotAt"],
            "freeAt": REWARDS["freeAt"],
            "bondAt": REWARDS["bondAt"],
        },
        "relics": {k: RELICS[k] for k in (*r.relics, *r.offers)},
        "badges": {k: BADGES[k] for k in profile.achievements},
        "badge_count": len(BADGES),
        "enemy": enemy["key"] if enemy else "bud",
        "next": {k: enemy[k] for k in ("name", "element")} if enemy else None,
        "battle": battle_view(r.battle) if r.battle else None,
        "recipes": [t.model_dump(mode="json") for t in templates()],
        "library": [entry.model_dump(mode="json") for entry in profile.library],
        "history": [entry.model_dump(mode="json") for entry in profile.history[-30:]],
    }
