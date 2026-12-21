"""受限自然语言和手动顺序都只引用已有技能。战斗只读已确认条件。"""

import re
from uuid import uuid4

from pydantic import TypeAdapter

from petforge_bridge.battle.availability import CONDITIONS
from petforge_bridge.battle.deck import starter
from petforge_bridge.schema.battle import Order, Strategy
from petforge_bridge.schema.models import Title

_PATTERNS = (
    (
        "threat",
        r"(?:等到?|当|如果)?(?:对方|对手|敌人|岩蟹|敌方|它|Boss)?(?:要|将要|准备|预告)?(?:重击|蓄力|放大招)(?:时|的时候)?",
    ),
    ("opening", r"(?:开局|一开局|开场|第一回合|第1回合|一上来)(?:时)?"),
    ("low", r"(?:我方|自己)?(?:残血|血量低于三成|生命低于三成|血量低于30%|生命低于30%)(?:时)?"),
    ("woke", r"(?:刚|刚刚|一)?(?:苏醒|醒来|睡醒)(?:时|后)?"),
    ("shielded", r"(?:身上)?有(?:护)?盾(?:时)?"),
    ("asleep", r"睡着(?:时|后)?"),
    ("third", r"每(?:三|3)回合"),
    ("always", r"(?:总是|优先|每回合|随时)"),
)
WHEN = {**CONDITIONS, "opening": "开场", "always": "随时"}


def available(p):
    return (*starter(), *(c for c in p.run.cards if c.rule.scope == "battle"))


def _phrase(text, cards):
    line = re.sub(r"[，,。！!\s]", "", text)
    for when, pattern in _PATTERNS:
        matched = re.fullmatch(
            pattern + r"(?:就|才|先|优先)?(?:用|打出|放|使用)?[「《“]?(.+?)[」》”]?", line
        )
        if not matched:
            continue
        possible = [c for c in cards if c.rule.name == matched.group(1)]
        if len(possible) == 1:
            return {"uid": possible[0].uid, "when": when}
        if possible:
            raise ValueError("存在同名招式，请在手动编辑里选定版本")
    raise ValueError("暂时只认条件和已学招名，如「开场就赖床」。新增效果请到铸造台。")


def prepare(p, *, name, phrase="", orders=(), fallback="auto"):
    if p.run.phase != "camp":
        raise ValueError("教导只能在营地修改")
    name = TypeAdapter(Title).validate_python(name)
    cards = available(p)
    if phrase:
        if orders or len(phrase) > 160:
            raise ValueError("请分开使用教导语句和手动编辑")
        orders = tuple(_phrase(s, cards) for s in re.split(r"[；;\n]", phrase) if s.strip())
    if not 1 <= len(orders) <= 5:
        raise ValueError("请安排 1～5 条教导")
    rules = tuple(_order(row, cards, p.run.copies) for row in orders)
    version = 1 + sum(s.name == name for s in p.lessons)
    return Strategy(
        uid="pending",
        name=name,
        version=version,
        orders=rules,
        fallback=fallback,
        source="phrase" if phrase else "manual",
    )


def _order(row, cards, copies):
    if set(row) != {"uid", "when"} or row["when"] not in WHEN:
        raise ValueError("教导只允许选择条件和招式")
    card = next((c for c in cards if c.uid == row["uid"]), None)
    if not card:
        raise ValueError("未持有这张牌，无法新增教导")
    return Order(
        when=row["when"],
        uid=card.uid,
        label=card.rule.name,
        blueprint=copies.get(card.uid, card.uid),
    )


def teach(p, **settings):
    lesson = prepare(p, **settings).model_copy(update={"uid": uuid4().hex})
    phrases = {**p.phrases, lesson.uid: settings.get("phrase", "")}
    return p.model_copy(
        update={"lessons": (*p.lessons, lesson), "active_lesson": lesson.uid, "phrases": phrases}
    )


def select(p, uid):
    if p.run.phase != "camp" or (uid and uid not in {s.uid for s in p.lessons}):
        raise ValueError("请在营地选择已有教导")
    return p.model_copy(update={"active_lesson": uid})


def active(p):
    lesson = next((s for s in p.lessons if s.uid == p.active_lesson), None)
    if not lesson:
        return None
    # 只按确认过的版本和复刻来源映射，同名新卡不能冒充旧卡。
    owned = {c.uid for c in available(p)}
    sources = {old: key for key, old in p.run.copies.items() if key in owned}

    def resolve(order):
        original = order.blueprint or p.run.copies.get(order.uid, order.uid)
        uid = (
            order.uid
            if order.uid in owned
            else (original if original in owned else sources.get(original, original))
        )
        return order.model_copy(update={"uid": uid})

    return lesson.model_copy(update={"orders": tuple(resolve(o) for o in lesson.orders)})
