"""按已确认的作品标识复刻，不经生成器。"""

from uuid import uuid4

from petforge_bridge.collection.capacity import require_room
from petforge_bridge.compiler.api import in_camp
from petforge_bridge.meta.progress import check, snapshot
from petforge_bridge.meta.settlement import block, blueprint
from petforge_bridge.schema.models import Card


def reproduce(p, uid):
    in_camp(p)
    r = p.run
    if r.job or r.wish:
        raise ValueError("请先处理当前铸造")
    item = blueprint(p, uid)
    if item.lost_in == r.uid:
        raise ValueError("遗失的配方在撤销当局只能查阅")
    view = snapshot(p)
    rule = item.card.rule
    check(view, tuple(e.kind for e in rule.effects))
    require_room(view.capacity, view.used)
    if r.ore < 3:
        raise ValueError("复刻需要 3 铸料")
    card = Card(uid=uuid4().hex, rule=rule, source="copy", version=item.card.version)
    changes = {
        "cards": (*r.cards, card),
        "ore": r.ore - 3,
        "copies": {**r.copies, card.uid: uid},
        "latest": block(r, uid, "已复刻"),
        "pinned": card.uid if rule.scope == "battle" else r.pinned,
    }
    return p.model_copy(update={"run": r.model_copy(update=changes)})
