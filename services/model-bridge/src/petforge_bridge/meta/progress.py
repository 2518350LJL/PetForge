"""只读进度快照，版本、已解锁原语和单次资源分别校验。"""

from random import Random

from petforge_bridge.collection.capacity import capacity, occupied
from petforge_bridge.content import BADGES, RELICS, REWARDS
from petforge_bridge.schema.models import Key, Record
from petforge_bridge.schema.profile import Profile

BASIC = (
    "hit",
    "guard",
    "heal",
    "burn",
    "double",
    "drain",
    "attack",
    "defense",
    "speed",
    "focus",
    "energy",
    "reflect",
    "sleep",
    "wake",
    "dodge",
    "stun",
    "break_back",
    "wake_guard",
    "wake_hit",
)
ADVANCED = ("dream", "echo_guard", "sleep_guard", "alarm")
ALL = BASIC + ADVANCED


class Progress(Record):
    run_id: Key
    revision: int
    version: int = 1
    opened: tuple[str, ...]
    ore: int
    seeds: int
    capacity: int
    used: int


def snapshot(profile: Profile) -> Progress:
    run = profile.run
    carried = len(run.carried)
    used = occupied(len(run.cards) - carried, carried, profile.free_signatures)
    return Progress(
        run_id=run.uid,
        revision=profile.revision,
        ore=run.ore,
        seeds=run.seeds,
        used=used,
        capacity=capacity(profile.bonus_slots),
        opened=BASIC + tuple(k for k in ADVANCED if k in profile.unlocked),
    )


def check(view: Progress, kinds: tuple[str, ...], expected: Progress | None = None):
    if expected is not None and expected != view:
        raise ValueError("进度已过期，请重新查看")
    for kind in kinds:
        if kind not in ALL:
            raise ValueError(f"当前版本不支持 {kind}")
        if kind not in view.opened:
            raise ValueError(f"尚未解锁 {kind}，可以保留创意")


def award(p, flags):
    earned = tuple(k for k in BADGES if k in flags and k not in p.achievements)
    if not earned:
        return p
    achievements = (*p.achievements, *earned)
    bonus = max(p.bonus_slots, sum(len(achievements) >= n for n in REWARDS["slotAt"]))
    run = p.run.model_copy(update={"earned": (*p.run.earned, *earned)})
    return p.model_copy(update={"run": run, "achievements": achievements, "bonus_slots": bonus})


def offers(seed, cleared, relics):
    pool = [key for key in RELICS if key not in relics]
    return tuple(Random(f"loot:{seed}:{cleared}").sample(pool, min(3, len(pool))))


def take(p, uid):
    run = p.run
    if run.phase != "camp" or uid not in run.offers or run.loot_taken:
        raise ValueError("此遗物不可选或本次收获已领")
    run = run.model_copy(update={"offers": (), "relics": (*run.relics, uid), "loot_taken": True})
    return p.model_copy(update={"run": run})


def bond_slots(p):
    return sum(p.xp >= n for n in REWARDS["bondAt"])


def improve(p, rank):
    r = p.run
    xp = p.xp + rank
    new = tuple(
        key for key, limit in REWARDS["unlockAt"].items() if xp >= limit and key not in p.unlocked
    )
    free = sum(xp >= t for t in REWARDS["freeAt"])
    trait = temperament(r.battle)
    memory = f"{r.battle.foe.name} · {r.battle.turn} 回合 · " + ("胜" if rank else "败")
    votes = sum(1 for b in r.reports if any(e.kind == "sleep" for e in b.events))
    changes = {
        "xp": xp,
        "free_signatures": max(free, p.free_signatures),
        "unlocked": (*p.unlocked, *new),
        "personality": trait,
        "wins": p.wins + int(bool(rank)),
        "memory": (*p.memory[-19:], memory),
    }
    run = r.model_copy(
        update={
            "unlocked_now": new,
            "offers": offers(r.seed, r.cleared, r.relics) if r.phase == "camp" else (),
            "loot_taken": False,
            "hourglasses": r.hourglasses + int(rank > 0 and r.cleared == 1),
            "growth": votes,
        }
    )
    return discover(p.model_copy(update={**changes, "run": run}), r.battle)


def temperament(b):
    kinds = {e.kind for e in b.events}
    if b.winner == "pet" and b.pet.hp * 5 <= b.pet.max_hp:
        return "坚韧"
    if "sleep" in kinds:
        return "慵懒"
    if "absorb" in kinds:
        return "谨慎"
    return "勇敢"


def discover(p, b):
    flags = discovery_events(b)
    records = {
        key: tuple(e for e in b.events if e.seq in seqs)
        for key, seqs in flags.items()
        if key not in p.discoveries
    }
    updated = p.model_copy(update={"discoveries": {**p.discoveries, **records}})
    return award(updated, tuple(flags))


def discovery_events(b):
    result = {}
    handmade = {c.uid for c in b.cards if c.source != "base"}
    kinds = {e.kind for e in b.events}
    for e in b.events:
        pred = b.events[e.cause - 1] if e.cause else None
        if e.kind == "dream_hit" and e.amount:
            result["dream"] = (e.cause, e.seq)
        if e.kind == "echo_guard" and pred and pred.kind == "break_back":
            result["repair"] = (pred.cause, pred.seq, e.seq)
        if e.kind == "wake_hit" and pred and pred.kind == "wake" and pred.cause:
            prev = b.events[pred.cause - 1]
            if prev.kind == "sleep" and prev.step == e.step:
                result["alarm"] = (prev.seq, pred.seq, e.seq)
        if e.kind == "dream_heal" and pred and pred.kind == "wake" and not pred.amount:
            result["safe"] = (pred.seq, e.seq)
        if (
            e.uid in handmade
            and e.kind
            in ("dream_hit", "break_back", "echo_guard", "wake_hit", "wake_guard", "reflect")
            and e.amount
        ):
            result["inventor"] = (e.cause, e.seq)
    if b.winner == "pet":
        if not kinds & {"hit", "basic", "burn_hit"} and kinds & {
            "dream_hit",
            "break_back",
            "reflect",
            "wake_hit",
        }:
            result["quiet"] = tuple(
                e.seq
                for e in b.events
                if e.kind in {"result", "dream_hit", "break_back", "reflect", "wake_hit"}
            )[-5:]
        if 0 < b.pet.hp * 5 < b.pet.max_hp:
            result["last"] = (len(b.events),)
    return result


def favorite(p, uid):
    if uid not in p.discoveries:
        raise ValueError("先在战斗中达成奇效")
    if uid in p.favorites:
        return p
    return p.model_copy(update={"favorites": (*p.favorites, uid)})
