"""工坊生成可预览方案。混沌结果保存在本机，由展示层在确认前隐藏。"""

from random import Random

from petforge_bridge.compiler.api import in_camp
from petforge_bridge.compiler.balance import assess
from petforge_bridge.meta.progress import check, snapshot
from petforge_bridge.meta.settlement import commit
from petforge_bridge.schema.models import Proposal
from petforge_bridge.schema.profile import Work


def _different(effects):
    return tuple(
        e for i, e in enumerate(effects) if not any(prev.kind == e.kind for prev in effects[:i])
    )[:4]


def _make(name, element, energy, effects, scope="battle"):
    effects = _different(effects)
    payload = [item.model_dump() for item in effects]
    constraints = [{"kind": "uses", "count": 2}] if any(e.kind == "energy" for e in effects) else []
    raw = Proposal(
        name=name[:24],
        element=element,
        energy=energy,
        effects=payload,
        constraints=constraints,
        scope=scope,
    )
    return assess(raw)


def _extra(kind):
    return Proposal(name="材料", element="土", effects=[{"kind": kind, "amount": 6}]).effects[0]


def _boost(effect):
    for attr in ("amount", "turns", "percent"):
        if hasattr(effect, attr):
            old = getattr(effect, attr)
            delta = max(1, old // 2)
            return effect.model_copy(update={attr: old + delta})
    return effect


def _evolution(rule):
    first = rule.effects[0]
    other = {
        "guard": "break_back",
        "sleep": "wake_hit",
        "reflect": "guard",
        "hit": "burn",
        "wake_hit": "wake_guard",
        "break_back": "guard",
        "alarm": "wake_hit",
    }.get(first.kind, "guard")
    up = (_boost(first), *rule.effects[1:])
    link = (first, _extra(other), *rule.effects[1:])
    if rule.scope == "run":
        kind = "attack" if first.kind != "attack" else "defense"
        link = (first, _extra(kind).model_copy(update={"amount": 1}))
    return (
        _make("精炼·" + rule.name, rule.element, rule.energy + 1, up, rule.scope),
        _make("共鸣·" + rule.name, rule.element, rule.energy + 1, link, rule.scope),
    )


def _offspring(left, right):
    a, b = left.effects[0], right.effects[0]
    more = _extra("guard" if a.kind != "guard" else "break_back")
    return (
        _make(
            left.name + "·" + right.name,
            left.element,
            max(left.energy, right.energy) + 1,
            (a, b if a.kind != b.kind else more),
        ),
        _make(
            "月影·" + right.name,
            right.element,
            3,
            (b, _extra("wake_hit" if b.kind != "wake_hit" else "guard")),
        ),
        _make(
            "曙光·" + left.name, left.element, 3, (a, _extra("heal" if a.kind != "heal" else "hit"))
        ),
    )


def _chaos(p, first, second):
    # 只取稳定的材料属性与局种，关闭窗口、调换顺序不能刷新结果。
    names = sorted([c.rule.model_dump_json() for c in (first, second)])
    rng = Random(f"{p.run.seed}:{names}")
    failed = rng.random() < 0.34
    if failed:
        return (_make("睡过头的钟", "土", 2, (_extra("wake_guard"),)),), True
    outcome = rng.choice(("hit", "drain", "break_back", "heal", "wake_hit"))
    power = rng.randrange(12, 23)
    core = _extra(outcome).model_copy(update={"amount": power})
    return (
        _make("梦裂·" + first.rule.name, second.rule.element, 4, (core, first.rule.effects[0])),
    ), False


def plan(p, *, token, mode, materials):
    in_camp(p)
    r = p.run
    if r.wish or r.draft or r.job:
        raise ValueError("请先处理当前铸造")
    if token in r.forged:
        raise ValueError("加工已完成")
    ids = tuple(materials)
    if len(set(ids)) != len(ids) or len(ids) != (1 if mode == "evolve" else 2):
        raise ValueError("请选择所需数量的不同材料")
    held = {c.uid: c for c in r.cards if c.uid not in r.carried}
    if any(key not in held for key in ids):
        raise ValueError("材料不在身上或是本局带入的本命")
    a = held[ids[0]]
    failed = False
    if mode == "evolve":
        choices = _evolution(a.rule)
    elif mode == "chaos":
        choices = ()  # 只有接受风险后才生成，避免预览和自动存档提前泄露结果。
    elif mode in ("focus", "regular"):
        choices = _offspring(a.rule, held[ids[1]].rule)[: 1 if mode == "focus" else 3]
    else:
        raise ValueError("未知加工方式")
    for q in choices:
        check(snapshot(p), tuple(e.kind for e in q.rule.effects))
    price = {"evolve": 3, "focus": 4, "regular": 3, "chaos": 2}[mode]
    job = Work(token=token, mode=mode, materials=ids, price=price, choices=choices, failed=failed)
    return p.model_copy(update={"run": r.model_copy(update={"job": job})})


def complete(p, token, choice, accept=False):
    r = p.run
    j = r.job
    if not j or j.mode != "chaos" or token in r.forged:
        return commit(p, token, choice, accept)
    if not accept or j.token != token or choice != 0:
        raise ValueError("请确认本次混沌融合的风险")
    held = {c.uid: c for c in r.cards}
    if not all(k in held for k in j.materials):
        raise ValueError("材料状态变化")
    choices, failed = _chaos(p, *(held[k] for k in j.materials))
    job = j.model_copy(update={"choices": choices, "failed": failed})
    resolved = p.model_copy(update={"run": r.model_copy(update={"job": job})})
    return commit(resolved, token, choice, accept)
