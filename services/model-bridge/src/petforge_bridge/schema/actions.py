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


class Trial(Record):
    code: str = Field(default="", max_length=40)
    difficulty: Literal["calm", "normal", "hard", "nightmare"] = "normal"


class Inscription(Record):
    trigger: Literal["break", "wake"]


class Embark(Record):
    difficulty: Literal["calm", "normal", "hard", "nightmare"] | None = None
    code: str = Field(default="", max_length=40)
    carry: tuple[Key, ...] | None = Field(default=None, max_length=3)


class OptionalSkill(Record):
    uid: Key | None


class Process(Record):
    mode: Literal["evolve", "focus", "regular", "chaos"]
    materials: tuple[Key, ...] = Field(min_length=1, max_length=2)


class Commit(Token):
    choice: int = Field(ge=0, le=2, strict=True)
    accept: StrictBool = False


class OrderInput(Record):
    uid: Key
    when: Key


class Lesson(Record):
    name: Title
    phrase: str = Field(default="", max_length=160)
    orders: tuple[OrderInput, ...] = Field(default=(), max_length=5)
    fallback: Literal["basic", "wait", "auto"] = "auto"


class Report(Record):
    index: int = Field(strict=True, ge=0, le=3)


ACTIONS = {
    "restart": Empty,
    "plan": Process,
    "commit": Commit,
    "discard": Token,
    "undo": Skill,
    "release": Skill,
    "copy": Skill,
    "pin": OptionalSkill,
    "bind": Skill,
    "take": Skill,
    "teach": Lesson,
    "test_lesson": Lesson,
    "select_lesson": OptionalSkill,
    "favorite": Skill,
    "report": Report,
    "forge": Creation,
    "negotiate": Negotiate,
    "reroll": Token,
    "configure": Configure,
    "offline": Empty,
    "inscribe": Inscription,
    "practice": Trial,
    "leave": Empty,
    "start": Embark,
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
    return ACTIONS[action].model_validate(data).model_dump(exclude_unset=action != "practice")
