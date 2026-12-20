"""只读进度快照，版本、已解锁原语和单次资源分别校验。"""

from petforge_bridge.collection.capacity import capacity, occupied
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
