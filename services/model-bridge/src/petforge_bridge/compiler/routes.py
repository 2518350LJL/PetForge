"""入口切换、同次候选重看、改价和技术故障。后台任务仅持有请求标识。"""

import hashlib
import json
from random import Random

from petforge_bridge.compiler.api import _require, cancel, in_camp, note, offer, quote_for, request
from petforge_bridge.compiler.fallback import templates
from petforge_bridge.llm.cloud import ModelUnavailable
from petforge_bridge.meta.progress import snapshot
from petforge_bridge.schema.models import Proposal

_TITLES = (
    "月亮借我一晚",
    "晚安，明天还你",
    "被窝里的山大王",
    "退退退！",
    "禁止早八",
    "猫爪收据",
    "刚才那招再来一遍",
    "一枕碎星",
    "我先眯一会儿",
    "咸鱼翻身式",
)


def sketch(intent, name):
    """离线只匹配明确标注的配方。补充说明优先，未识别时仍允许玩家亲自选配方。"""
    rules = (
        ("刺猬|荆棘|破盾", 4),
        ("反弹|反伤|归还|退回|镜", 1),
        ("护盾|结界|铁壁|盾|墙", 2),
        ("醒来时|惊醒|闹钟|苏醒时", 6),
        ("叫醒|唤醒|醒来|苏醒", 9),
        ("睡|赖床|小憩", 8),
        ("吸|偷血", 3),
        ("奶|回血|治疗|恢复生命", 10),
        ("躲|落空|闪|装死", 5),
        ("秒|毁灭|必杀|终结|大招", 7),
        ("加攻|攻击力|蓄势", 11),
    )
    for line in (intent, name):
        for patterns, index in rules:
            for word in patterns.split("|"):
                if word in line and not any(
                    prefix + word in line for prefix in ("不要", "不想", "不", "别", "无需")
                ):
                    return index
    return 0


def infer_element(text, default):
    terms = {
        "火": "火炎燃烬热日",
        "水": "水冰海潮雪霜雨",
        "木": "木叶草林藤风",
        "土": "土石岩山地沙",
        "金": "金铁钢银铜剑",
    }
    return next((k for k, v in terms.items() if any(ch in text for ch in v)), default)


def _local(wish, run, idx):
    pool = templates()
    rng = Random(f"{run.seed}:{wish.signature}")
    if wish.invited or wish.generation:
        index = (rng.randrange(len(pool)) + wish.generation) % len(pool)
        name = _TITLES[(rng.randrange(len(_TITLES)) + wish.generation) % len(_TITLES)]
    else:
        index = sketch(wish.intent, wish.name) if idx is None else idx
        name = wish.name
    if not 0 <= index < len(pool):
        raise ValueError("未知模板")
    rule = pool[index]
    element = infer_element((wish.name or name) + wish.intent, rule.element)
    return rule.model_copy(update={"name": wish.name or name, "element": element})


def _signature(p, values):
    args = (p.run.creations, p.run.cleared, values)
    return hashlib.sha256(json.dumps(args, sort_keys=True).encode()).hexdigest()


def forge(
    p,
    *,
    token,
    source,
    name,
    intent="",
    manual=None,
    element=None,
    cost="limit",
    invited=False,
    index=None,
):
    if index is not None and (source != "template" or invited):
        raise ValueError("只有选择模板时才能指定配方")
    if source != "manual" and manual is not None:
        raise ValueError("此入口不接收手动效果")
    if source == "manual" and (manual is None or invited):
        raise ValueError("请先选择手动效果")
    payload = manual.model_dump(mode="json") if isinstance(manual, Proposal) else manual
    values = (source, name.strip(), intent.strip(), invited, payload, index)
    signature = _signature(p, values)
    old = p.run.cache.get(signature)
    if not old and p.run.cache:
        # 首次载入 M5 的同局历史候选时，兼容曾包含存档身份的旧键。
        legacy = (p.run.uid, len(p.library), p.run.cleared, values)
        key = hashlib.sha256(json.dumps(legacy, sort_keys=True).encode()).hexdigest()
        old = p.run.cache.get(key)
    waiting = request(
        p,
        name,
        intent,
        token=token,
        source=source,
        invited=invited,
        signature=signature,
        element=element,
        concession=cost,
        generation=old.generation if old else 0,
    )
    if old:
        return offer(waiting, token, old.raw, model=old.model)
    if source == "manual":
        return offer(waiting, token, Proposal.model_validate(payload))
    if source == "template":
        return offer(waiting, token, _local(waiting.run.wish, p.run, index))
    return waiting


def reroll(p, token, *, new_token):
    in_camp(p)
    wish = _require(p.run.wish, token, p)
    _require(p.run.draft, token, p)
    if not wish.signature or wish.source == "manual":
        raise ValueError("手动配方请直接修改")
    if p.run.ore < 1:
        raise ValueError("重抽需要 1 铸料")
    updated = request(
        p,
        wish.name,
        wish.intent,
        source=wish.source,
        token=new_token,
        invited=wish.invited,
        generation=wish.generation + 1,
        signature=wish.signature,
        element=wish.element,
        concession=wish.concession,
        reroll=True,
    )
    if wish.source == "template":
        return offer(updated, new_token, _local(updated.run.wish, p.run, None))
    return updated


def negotiate(p, token, *, cost, element=None):
    in_camp(p)
    original = _require(p.run.wish, token, p)
    draft = _require(p.run.draft, token, p)
    wish = original.model_copy(update={"concession": cost, "element": element or original.element})
    revised = draft.model_copy(update={"quote": quote_for(wish, draft.raw)})
    run = p.run.model_copy(update={"wish": wish, "draft": revised})
    return p.model_copy(
        update={
            "run": run,
            "history": (*p.history, note(revised, "amended", notes=revised.quote.notes)),
        }
    )


def complete_cloud(game, cloud, token, ticket=None):
    p = game.read()
    wish = p.run.wish
    if not wish or wish.token != token or wish.source != "cloud" or p.run.draft:
        return
    try:
        model = cloud.summary()["model"]
        raw = cloud.generate(wish, snapshot(p).opened, ticket=ticket)
        game.apply(offer, token, raw, model=model, origin="cloud")
    except (ValueError, ModelUnavailable) as error:
        reason = (
            str(error) if isinstance(error, ModelUnavailable) else "规则冲突，请调整条件或手动拼装"
        )
        try:
            game.apply(cancel, token, reason)
        except ValueError:
            # 玩家已切换或取消，迟到结果不得改变当前请求。
            return
