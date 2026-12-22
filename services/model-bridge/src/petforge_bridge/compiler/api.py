"""服务端只接受原始意图与类型明确的候选，确认时重新核实资源和规则。"""

from datetime import UTC, datetime
from uuid import uuid4

from pydantic import TypeAdapter

from petforge_bridge.collection.capacity import require_room
from petforge_bridge.compiler.balance import assess
from petforge_bridge.meta.progress import award, check, snapshot
from petforge_bridge.schema.models import Card, Proposal, Title
from petforge_bridge.schema.profile import Blueprint, Draft, History, Profile, Wish

_TITLE = TypeAdapter(Title)


def note(item, status: str, *, card=None, notes=()):
    return History(
        token=item.token,
        source=item.source,
        at=datetime.now(UTC).isoformat(),
        name=item.name,
        intent=item.intent,
        status=status,
        proposal=getattr(item, "raw", None),
        quote=getattr(item, "quote", None),
        notes=tuple(notes),
        model=getattr(item, "model", ""),
        card_id=card.uid if card else None,
    )


def in_camp(p):
    if p.run.phase != "camp":
        raise ValueError("仅可在战间营地操作")


def _check_room(p):
    view = snapshot(p)
    require_room(view.capacity, view.used)
    if view.seeds < 1:
        raise ValueError("需要一枚技能种子")


def request(
    p: Profile,
    name: str,
    intent: str,
    *,
    token: str,
    source: str,
    invited=False,
    concession="limit",
    generation=0,
    signature="",
    element=None,
    reroll=False,
) -> Profile:
    in_camp(p)
    if p.run.job:
        raise ValueError("请先完成当前加工")
    _check_room(p)
    if source not in {"manual", "external", "template", "cloud"}:
        raise ValueError("未知创作入口")
    cleaned = "" if invited and not name.strip() else _TITLE.validate_python(name)
    if len(intent) > 320 or any(ord(c) < 32 and c not in "\n\t" for c in intent):
        raise ValueError("请用 320 字以内说明创意")
    if "永远先手" in intent and "永远后手" in intent:
        raise ValueError("先手和后手冲突，请保留一种")
    item = Wish(
        token=token,
        run_id=p.run.uid,
        source=source,
        name=cleaned,
        intent=intent,
        invited=invited,
        concession=concession,
        generation=generation,
        signature=signature,
        element=element,
        reroll=reroll,
    )
    if p.run.wish == item:
        return p
    if any(h.token == token for h in p.history):
        raise ValueError("本次请求已过期")
    run = p.run.model_copy(update={"wish": item, "draft": None})
    return p.model_copy(update={"run": run, "history": (*p.history, note(item, "requested"))})


def _require(item, token, p):
    if not item or item.token != token or item.run_id != p.run.uid:
        raise ValueError("候选已过期或已取消")
    return item


def quote_for(wish, raw):
    actual = raw.model_copy(
        update={"name": wish.name or raw.name, "element": wish.element or raw.element}
    )
    return assess(actual, wish.concession)


def offer(p: Profile, token: str, proposal: Proposal, *, model="", origin=None) -> Profile:
    in_camp(p)
    wish = _require(p.run.wish, token, p)
    if origin and wish.source != origin:
        raise ValueError("请求来源不匹配")
    if p.run.draft:
        if p.run.draft.raw == proposal:
            return p
        raise ValueError("本次请求已有候选，不能用迟到结果覆盖")
    raw = Proposal.model_validate(proposal)
    quote = quote_for(wish, raw)
    view = snapshot(p)
    missing = tuple(e.kind for e in quote.rule.effects if e.kind not in view.opened)
    draft = Draft(
        token=token,
        run_id=p.run.uid,
        name=wish.name,
        intent=wish.intent,
        raw=raw,
        quote=quote,
        source=wish.source,
        missing=missing,
        model=model,
        generation=wish.generation,
    )
    price = int(wish.reroll and not missing)
    if p.run.ore < price:
        raise ValueError("重抽需要 1 铸料")
    cache = {**p.run.cache, wish.signature: draft} if wish.signature else p.run.cache
    run = p.run.model_copy(update={"draft": draft, "cache": cache, "ore": p.run.ore - price})
    ideas = (*p.ideas, draft) if missing else p.ideas
    entry = note(draft, "locked" if missing else "preview", notes=quote.notes)
    return p.model_copy(update={"run": run, "ideas": ideas, "history": (*p.history, entry)})


def cancel(p, token, reason="cancelled"):
    in_camp(p)
    item = _require(p.run.draft or p.run.wish, token, p)
    run = p.run.model_copy(update={"wish": None, "draft": None})
    return p.model_copy(update={"run": run, "history": (*p.history, note(item, reason))})


def confirmed(p, token):
    return any(h.token == token and h.status == "confirmed" for h in p.history)


def confirm(p: Profile, token: str) -> Profile:
    if confirmed(p, token):
        return p
    in_camp(p)
    d = _require(p.run.draft, token, p)
    if d.mode != "new":
        raise ValueError("请在原铸造入口确认")
    _check_room(p)
    wish = _require(p.run.wish, token, p)
    q = quote_for(wish, d.raw)
    if q != d.quote:
        raise ValueError("报价过期，请重新预览")
    check(snapshot(p), tuple(e.kind for e in q.rule.effects))
    if p.run.ore < q.price:
        raise ValueError(f"铸料不足，还差 {q.price - p.run.ore}")
    card = Card(uid=uuid4().hex, source=d.source, rule=q.rule, version=1)
    run = p.run.model_copy(
        update={
            "seeds": p.run.seeds - 1,
            "creations": p.run.creations + 1,
            "ore": p.run.ore - q.price,
            "cards": (*p.run.cards, card),
            "draft": None,
            "wish": None,
            "pinned": card.uid if card.rule.scope == "battle" else p.run.pinned,
        }
    )
    recipe = Blueprint(card=card, rare=q.rare)
    result = p.model_copy(
        update={
            "run": run,
            "library": (*p.library, recipe),
            "history": (*p.history, note(d, "confirmed", card=card, notes=q.notes)),
        }
    )
    return award(result, ("rare",)) if q.rare else result
