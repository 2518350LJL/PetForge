"""一次提交同时结算素材、成品、图鉴和余额。撤销资格只属于最后一次融合。"""

from uuid import uuid4

from petforge_bridge.collection.capacity import require_room
from petforge_bridge.content import WORLD
from petforge_bridge.meta.progress import award, bond_slots, check, snapshot
from petforge_bridge.schema.battle import Control
from petforge_bridge.schema.expedition import share
from petforge_bridge.schema.models import Card
from petforge_bridge.schema.profile import Blueprint, Fusion, Run


def blueprint(p, uid):
    item = next((e for e in p.library if e.card.uid == uid), None)
    if not item:
        raise ValueError("找不到对应的蓝图版本")
    return item


def block(r, uid, reason):
    if r.latest and uid == r.latest.product and not r.latest.blocked:
        return r.latest.model_copy(update={"blocked": reason})
    return r.latest


def _idle(p):
    if p.run.phase != "camp" or p.run.job or p.run.wish:
        raise ValueError("请先回到营地并完成当前操作")


def discard_plan(p, token):
    if p.run.phase != "camp" or not p.run.job or p.run.job.token != token:
        raise ValueError("加工预览已过期")
    return p.model_copy(update={"run": p.run.model_copy(update={"job": None})})


def _validate(p, token, choice, accept):
    r = p.run
    j = r.job
    if r.phase != "camp" or not j or j.token != token:
        raise ValueError("加工预览已过期")
    if type(choice) is not int or not 0 <= choice < len(j.choices):
        raise ValueError("请选定一项结果")
    if j.mode == "chaos" and accept is not True:
        raise ValueError("请先确认未知产物风险")
    if r.ore < j.price:
        raise ValueError("铸料不足")
    materials = tuple(c for c in r.cards if c.uid in j.materials)
    if len(materials) != len(j.materials):
        raise ValueError("材料状态变化，请重新预览")
    rule = j.choices[choice].rule
    check(snapshot(p), tuple(e.kind for e in rule.effects))
    return materials, rule


def commit(p, token, choice, accept=False):
    r = p.run
    if token in r.forged:
        if r.forged[token] != choice:
            raise ValueError("重复确认的选择不同")
        return p
    materials, rule = _validate(p, token, choice, accept)
    j = r.job
    evolve = j.mode == "evolve"
    card = Card(uid=uuid4().hex, version=1, source="evolve" if evolve else "fusion", rule=rule)
    parents = tuple(r.copies.get(key, key) for key in j.materials)
    level = 1 + max(blueprint(p, key).level for key in parents)
    item = Blueprint(
        card=card, level=level, parents=parents, failed=j.failed, rare=j.choices[choice].rare
    )
    slots = tuple(i for i, c in enumerate(r.cards) if c in materials)
    remaining = tuple(c for c in r.cards if c not in materials)
    latest = (
        block(r, j.materials[0], "再次加工")
        if evolve
        else Fusion(
            product=card.uid, inputs=materials, positions=slots, pinned=r.pinned, token=token
        )
    )
    run = r.model_copy(
        update={
            "cards": (*remaining, card),
            "pinned": card.uid if rule.scope == "battle" else None,
            "job": None,
            "latest": latest,
            "ore": r.ore - j.price,
            "forged": {**r.forged, token: choice},
        }
    )
    flags = tuple(
        k for k, v in (("failed", j.failed), ("rare", item.rare), ("evolved", evolve)) if v
    )
    return award(p.model_copy(update={"run": run, "library": (*p.library, item)}), flags)


def undo(p, uid):
    _idle(p)
    r = p.run
    latest = r.latest
    if not latest or latest.product != uid or latest.blocked:
        raise ValueError("只能撤销最近一次未参战、未再加工的融合")
    if r.hourglasses < 1:
        raise ValueError("需要一个时光沙漏")
    if uid not in {c.uid for c in r.cards}:
        raise ValueError("产物已不在持有区")
    view = snapshot(p)
    require_room(view.capacity, view.used)
    cards = tuple(c for c in r.cards if c.uid != uid)
    for pos, old in zip(latest.positions, latest.inputs, strict=True):
        cards = (*cards[:pos], old, *cards[pos:])
    library = tuple(
        e.model_copy(update={"lost_in": r.uid}) if e.card.uid == uid else e for e in p.library
    )
    pinned = latest.pinned if latest.pinned in {c.uid for c in cards} else None
    run = r.model_copy(
        update={
            "cards": cards,
            "hourglasses": r.hourglasses - 1,
            "pinned": pinned,
            "latest": latest.model_copy(update={"blocked": "已撤销"}),
        }
    )
    return p.model_copy(update={"run": run, "library": library})


def bind(p, uid):
    _idle(p)
    r = p.run
    if uid in p.signatures:
        return p.model_copy(update={"signatures": tuple(v for v in p.signatures if v != uid)})
    bp = blueprint(p, uid)
    if bp.lost_in or len(p.signatures) >= bond_slots(p):
        raise ValueError("本命位已满或遗失配方尚未重新取得")
    return p.model_copy(
        update={
            "signatures": (*p.signatures, uid),
            "run": r.model_copy(update={"latest": block(r, uid, "已绑定本命")}),
        }
    )


def pin(p, uid):
    if p.run.phase != "camp":
        raise ValueError("只能在战间更换常驻")
    if uid and not any(c.uid == uid and c.rule.scope == "battle" for c in p.run.cards):
        raise ValueError("这张技能不能设为常驻")
    return p.model_copy(update={"run": p.run.model_copy(update={"pinned": uid})})


def release(p, uid):
    _idle(p)
    r = p.run
    if uid in r.carried or uid not in {c.uid for c in r.cards}:
        raise ValueError("只能分解本局临时作品")
    run = r.model_copy(
        update={
            "cards": tuple(c for c in r.cards if c.uid != uid),
            "ore": r.ore + 1,
            "latest": block(r, uid, "已分解"),
            "pinned": None if r.pinned == uid else r.pinned,
        }
    )
    return p.model_copy(update={"run": run})


def finish(p):
    r = p.run
    if r.phase != "end" or not r.battle or not r.battle.winner:
        raise ValueError("对局未结束")
    if r.settled:
        return p
    amount = min(r.ore * WORLD["carryPercent"] // 100, WORLD["carryCap"])
    run = r.model_copy(
        update={
            "settled": True,
            "balance": r.ore,
            "ore": 0,
            "seeds": 0,
            "pinned": None,
            "cards": (),
            "carried": (),
            "relics": (),
            "hourglasses": 0,
            "offers": (),
            "control": Control(),
            "copies": {},
            "job": None,
            "draft": None,
            "wish": None,
            "cache": {},
            "latest": None,
        }
    )
    return p.model_copy(update={"run": run, "carry": amount, "adventures": p.adventures + 1})


def restart(p, seed=None):
    if p.run.phase != "end" or not p.run.settled:
        raise ValueError("请先完成本局结算")
    seed = seed if seed is not None else int(uuid4().hex[:8], 16)
    next_run = Run(
        uid=uuid4().hex,
        seed=seed,
        ore=p.carry,
        previous_code=share(p.run),
        difficulty=p.run.difficulty,
    )
    return p.model_copy(update={"run": next_run, "carry": 0})
