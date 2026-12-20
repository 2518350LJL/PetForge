"""只提供玩家能看到的信息。未知抽牌、未来种子和隐藏结果不送到前端。"""

from petforge_bridge.battle.availability import reason
from petforge_bridge.battle.control import restricted
from petforge_bridge.battle.run import foe_info
from petforge_bridge.battle.turns import advance, dangerous, enemy_power
from petforge_bridge.compiler.fallback import templates
from petforge_bridge.meta.progress import snapshot


def preview(profile, uid):
    b = profile.run.battle
    if profile.run.phase != "battle" or not b or not any(c.uid == uid for c in b.cards):
        raise ValueError("请选择战场上已有的技能")
    after = advance(b, uid)
    return {
        "cost": b.pet.energy - after.pet.energy,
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
    return {**value, "cards": cards, "incoming": enemy_power(b), "danger": dangerous(b)}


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
            "cleared",
            "cards",
            "carried",
            "pinned",
            "ore",
            "seeds",
            "relics",
            "hourglasses",
            "draft",
            "wish",
            "stars",
            "tutorial",
            "offers",
        },
    )
    progress = snapshot(profile).model_dump(mode="json")
    return {
        "revision": profile.revision,
        "run": run,
        "progress": progress,
        "job": job_view(r.job),
        "enemy": enemy["key"] if enemy else "bud",
        "next": {k: enemy[k] for k in ("name", "element")} if enemy else None,
        "battle": battle_view(r.battle) if r.battle else None,
        "recipes": [t.model_dump(mode="json") for t in templates()],
        "library": [entry.model_dump(mode="json") for entry in profile.library],
        "history": [entry.model_dump(mode="json") for entry in profile.history[-30:]],
    }
