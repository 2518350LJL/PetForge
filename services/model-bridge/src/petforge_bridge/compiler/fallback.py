"""可选配方，离线入口不会把模板标为模型推理。"""

from petforge_bridge.compiler.api import offer, request
from petforge_bridge.schema.models import Proposal

_RECIPES = (
    ("月牙劈", "金", 2, [{"kind": "hit", "amount": 12}]),
    ("火焰护盾", "火", 2, [{"kind": "reflect", "percent": 50}]),
    ("被窝结界", "土", 2, [{"kind": "guard", "amount": 11}]),
    ("长夜回甘", "木", 2, [{"kind": "drain", "amount": 8}]),
    ("刺猬梦境", "金", 2, [{"kind": "break_back", "amount": 10}]),
    ("装死", "水", 2, [{"kind": "dodge", "turns": 1}]),
    ("惊醒", "火", 2, [{"kind": "wake_hit", "amount": 11}]),
    ("星落", "火", 3, [{"kind": "hit", "amount": 40}]),
    ("午后小憩", "木", 1, [{"kind": "sleep", "turns": 1}, {"kind": "guard", "amount": 5}]),
    ("睡眼惺忪", "水", 1, [{"kind": "wake"}, {"kind": "heal", "amount": 3}]),
    ("回春草", "木", 2, [{"kind": "heal", "amount": 9}]),
    ("躺平蓄势", "金", 2, [{"kind": "attack", "amount": 3}]),
)


def templates():
    return tuple(
        Proposal(name=name, element=element, energy=energy, effects=effects)
        for name, element, energy, effects in _RECIPES
    )


def choose(p, index: int, name: str, *, token: str, intent="", element=None, concession="limit"):
    pool = templates()
    if type(index) is not int or not 0 <= index < len(pool):
        raise ValueError("请选择可用的模板")
    raw = Proposal.model_validate(
        {**pool[index].model_dump(), "element": element or pool[index].element}
    )
    waiting = request(p, name, intent, token=token, source="template", concession=concession)
    return offer(waiting, token, raw)
