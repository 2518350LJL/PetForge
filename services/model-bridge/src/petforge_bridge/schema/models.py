"""v1 提案只能描述行为。来源、版本、作品标识由服务在确认时写入。"""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt, StringConstraints, model_validator

from petforge_bridge.schema.limits import verify


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False)


Element = Literal["金", "木", "水", "火", "土"]
Origin = Literal["base", "manual", "template", "external", "cloud", "evolve", "fusion", "copy"]
Title = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, min_length=1, max_length=24, pattern=r"^[^\x00-\x1f\x7f]+$"
    ),
]
Key = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{1,64}$")]
Number = Annotated[StrictInt, Field(ge=-1000000, le=1000000)]
Condition = Literal["threat", "low", "full", "shielded", "asleep", "awake", "third", "woke"]


class Points(Record):
    kind: Literal[
        "hit",
        "guard",
        "heal",
        "burn",
        "double",
        "drain",
        "break_back",
        "wake_hit",
        "wake_guard",
        "echo_guard",
        "sleep_guard",
    ]
    amount: Number


class Boost(Record):
    kind: Literal["attack", "defense", "speed", "energy", "focus"]
    amount: Number


class Percent(Record):
    kind: Literal["reflect", "dream"]
    percent: Number


class Duration(Record):
    kind: Literal["sleep", "dodge", "stun"]
    turns: Number


class Switch(Record):
    kind: Literal["wake", "alarm"]


class Uses(Record):
    kind: Literal["uses"]
    count: Number


class Blood(Record):
    kind: Literal["blood"]
    percent: Number


class Trigger(Record):
    kind: Literal["when"]
    condition: Condition


RawEffect = Annotated[Points | Boost | Percent | Duration | Switch, Field(discriminator="kind")]
RawCost = Annotated[Uses | Blood | Trigger, Field(discriminator="kind")]


class Proposal(Record):
    name: Title
    element: Element
    effects: tuple[RawEffect, ...] = Field(min_length=1, max_length=4)
    energy: Number = 2
    constraints: tuple[RawCost, ...] = Field(default=(), max_length=3)
    scope: Literal["battle", "run"] = "battle"


class PointEffect(Points):
    amount: StrictInt = Field(ge=1, le=45)


class BoostEffect(Boost):
    amount: StrictInt = Field(ge=1, le=5)


class Reflect(Percent):
    kind: Literal["reflect"]
    percent: StrictInt = Field(ge=1, le=100)


class Dream(Percent):
    kind: Literal["dream"]
    percent: StrictInt = Field(ge=50, le=350)


class Timed(Duration):
    turns: StrictInt = Field(ge=1, le=3)


class UseLimit(Uses):
    count: StrictInt = Field(ge=1, le=3)


class HealthCost(Blood):
    percent: StrictInt = Field(ge=5, le=40)


Effect = Annotated[
    PointEffect | BoostEffect | Reflect | Dream | Timed | Switch, Field(discriminator="kind")
]
Cost = Annotated[UseLimit | HealthCost | Trigger, Field(discriminator="kind")]


class Rule(Record):
    name: Title
    element: Element
    energy: StrictInt = Field(ge=1, le=6)
    scope: Literal["battle", "run"]
    effects: tuple[Effect, ...] = Field(min_length=1, max_length=4)
    constraints: tuple[Cost, ...] = Field(max_length=3)


class Card(Record):
    uid: Key
    version: StrictInt = Field(ge=1, le=1)
    source: Origin
    rule: Rule

    @model_validator(mode="after")
    def verify_cost(self):
        verify(self.rule)
        return self
