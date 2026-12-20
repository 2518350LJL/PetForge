"""3～9 个自创槽与宠物本命位分开成长。"""


def capacity(rewards: int) -> int:
    return min(9, 3 + max(0, rewards))


def occupied(temporary: int, carried: int, free: int) -> int:
    return temporary + max(0, carried - free)


def require_room(limit: int, used: int):
    if used >= limit:
        raise ValueError("持有槽已满，先分解、融合或解锁新槽。种子已保留。")
