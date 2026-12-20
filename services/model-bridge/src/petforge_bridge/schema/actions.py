"""按玩家操作声明允许输入的字段，定价、进度和战斗结果只从服务获取。"""

from typing import Literal

from pydantic import Field, StrictBool

from petforge_bridge.schema.models import Element, Key, Proposal, Record, Title


class Empty(Record):
    pass


class Token(Record):
    token: Key


class Skill(Record):
    uid: Key


class Template(Record):
    index: int = Field(ge=0, strict=True)
    name: Title
    element: Element | None = None
    cost: Literal["limit", "blood", "energy"] = "limit"


class Permissions(Record):
    mode: Literal["auto", "manual", "allow"] = "auto"
    locked: tuple[Key, ...] = Field(default=(), max_length=16)
    allowed: tuple[Key, ...] = Field(default=(), max_length=16)
    reserve: int = Field(default=0, ge=0, le=10, strict=True)
    takeover: StrictBool = False


class Creation(Record):
    name: str = Field(max_length=24)
    source: Literal["template", "manual", "external", "cloud"]
    intent: str = Field(default="", max_length=320)
    invited: StrictBool = False
    index: int | None = Field(default=None, strict=True, ge=0, le=25)
    element: Element | None = None
    cost: Literal["limit", "blood", "energy"] = "limit"
    manual: Proposal | None = None


class Negotiate(Token):
    cost: Literal["limit", "blood", "energy"]
    element: Element | None = None


class Configure(Record):
    consent: StrictBool
    endpoint: str = Field(max_length=300)
    model: str = Field(max_length=120)
    key: str = Field(max_length=512, repr=False)
    limit: int = Field(ge=1, le=50, strict=True)


ACTIONS = {
    "forge": Creation,
    "negotiate": Negotiate,
    "reroll": Token,
    "configure": Configure,
    "offline": Empty,
    "start": Empty,
    "collect": Empty,
    "recover": Empty,
    "template": Template,
    "act": Skill,
    "preview": Skill,
    "control": Permissions,
    "confirm": Token,
    "cancel": Token,
}


def validate_action(action, data):
    if action not in ACTIONS:
        raise ValueError("当前版本不支持这种操作")
    return ACTIONS[action].model_validate(data).model_dump(exclude_unset=True)
