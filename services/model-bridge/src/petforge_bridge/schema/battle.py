"""战斗状态没有档案句柄、创作原文或计费信息。"""

from typing import Literal

from pydantic import Field

from petforge_bridge.schema.models import Card, Element, Record


class Fighter(Record):
    name: str
    hp: int = 60
    max_hp: int = 60
    attack: int = 8
    defense: int = 0
    speed: int = 8
    crit: int = 0
    element: Element = "土"
    guard: int = 0
    energy: int = 4


class Event(Record):
    seq: int
    turn: int
    step: int
    kind: str
    source: str
    uid: str = ""
    version: int = 1
    target: Literal["pet", "foe", "battle"] = "battle"
    amount: int = 0
    before: int | None = None
    after: int | None = None
    text: str = ""
    cause: int | None = None


class Perk(Record):
    kind: str
    value: int
    name: str
    uid: str


class Move(Record):
    name: str
    power: int = 0
    hits: int = 1
    threat: bool = False


class Control(Record):
    mode: Literal["auto", "manual", "allow"] = "auto"
    locked: tuple[str, ...] = ()
    allowed: tuple[str, ...] = ()
    reserve: int = Field(default=0, ge=0, le=10, strict=True)
    takeover: bool = False


class Order(Record):
    blueprint: str | None = None
    when: str
    uid: str
    label: str


class Strategy(Record):
    uid: str
    name: str
    version: int
    orders: tuple[Order, ...]
    fallback: Literal["auto", "basic", "wait"] = "auto"
    source: Literal["phrase", "manual"] = "manual"


class Battle(Record):
    level: Literal["calm", "normal", "hard", "nightmare"] = "calm"
    lesson: Strategy | None = None
    control: Control = Field(default_factory=Control)
    pattern: tuple[Move, ...] = ()
    winner: Literal["pet", "foe"] | None = None
    first: Literal["pet", "foe"] = "pet"
    innate: tuple[Perk, ...] = ()
    burn_ticks: int = 0
    pinned: str | None = None
    hand: tuple[str, ...] = ()
    intent: Move = Field(default_factory=lambda: Move(name="轻击"))
    pet: Fighter = Field(default_factory=lambda: Fighter(name="瞌睡猫"))
    foe: Fighter = Field(default_factory=lambda: Fighter(name="岩蟹"))
    cards: tuple[Card, ...] = ()
    events: tuple[Event, ...] = ()
    active: tuple[Perk, ...] = ()
    used: dict[str, int] = Field(default_factory=dict)
    turn: int = 1
    step: int = 0
    seed: int = 1
    actor: Literal["pet", "foe", "end"] = "pet"
    asleep: int = 0
    dream_damage: int = 0
    awake_turn: int = 0
    dodge: int = 0
    stun: int = 0
    burn: int = 0
