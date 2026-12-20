"""局内资源和跨局收藏分开存储，所有写入由同一服务事务提交。"""

from typing import Literal

from pydantic import Field

from petforge_bridge.schema.battle import Battle, Control
from petforge_bridge.schema.models import Card, Key, Origin, Proposal, Record, Rule


class Quote(Record):
    rule: Rule
    notes: tuple[str, ...]
    power: int
    budget: int
    price: int
    rare: bool


class Blueprint(Record):
    card: Card
    parents: tuple[Key, ...] = ()
    level: int = 1
    failed: bool = False
    rare: bool = False
    lost_in: Key | None = None


class Wish(Record):
    token: Key
    run_id: Key
    source: Origin
    name: str
    intent: str
    invited: bool = False
    generation: int = 0
    concession: Literal["limit", "energy", "blood"] = "limit"


class Draft(Record):
    token: Key
    run_id: Key
    name: str
    intent: str
    source: Origin
    raw: Proposal
    quote: Quote
    missing: tuple[str, ...] = ()
    parents: tuple[Key, ...] = ()
    mode: str = "new"
    model: str = ""
    generation: int = 0
    failed: bool = False


class History(Record):
    token: Key
    at: str
    source: Origin
    name: str
    intent: str
    status: str
    notes: tuple[str, ...] = ()
    card_id: Key | None = None
    model: str = ""


class Run(Record):
    uid: Key = "first"
    seed: int = 1
    length: Literal[3, 4] = 4
    phase: Literal["ready", "battle", "camp", "end"] = "ready"
    cleared: int = 0
    control: Control = Field(default_factory=Control)
    battle: Battle | None = None
    reports: tuple[Battle, ...] = ()
    route: tuple[str, ...] = ()
    stars: tuple[int, ...] = ()
    tutorial: bool = False
    offers: tuple[str, ...] = ()
    seeds: int = Field(default=0, ge=0)
    ore: int = Field(default=0, ge=0)
    cards: tuple[Card, ...] = ()
    carried: tuple[Key, ...] = ()
    pinned: Key | None = None
    relics: tuple[str, ...] = ()
    hourglasses: int = 0
    draft: Draft | None = None
    wish: Wish | None = None


class Profile(Record):
    format: Literal[1] = 1
    revision: int = 0
    run: Run = Field(default_factory=Run)
    unlocked: tuple[str, ...] = ()
    bonus_slots: int = 0
    signatures: tuple[Key, ...] = ()
    free_signatures: int = Field(default=0, ge=0, le=3)
    library: tuple[Blueprint, ...] = ()
    history: tuple[History, ...] = ()
    ideas: tuple[Draft, ...] = ()
    receipts: dict[str, str] = Field(default_factory=dict)
