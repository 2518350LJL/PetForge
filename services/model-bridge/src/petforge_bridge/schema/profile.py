"""局内资源和跨局收藏分开存储，所有写入由同一服务事务提交。"""

from typing import Literal

from pydantic import Field

from petforge_bridge.schema.battle import Battle, Control, Event, Strategy
from petforge_bridge.schema.models import Card, Element, Key, Origin, Proposal, Record, Rule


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
    signature: str = ""
    reroll: bool = False
    element: Element | None = None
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
    proposal: Proposal | None = None
    quote: Quote | None = None
    notes: tuple[str, ...] = ()
    card_id: Key | None = None
    model: str = ""


class Work(Record):
    token: Key
    mode: Literal["evolve", "focus", "regular", "chaos"]
    materials: tuple[Key, ...]
    choices: tuple[Quote, ...]
    price: int
    failed: bool = False


class Fusion(Record):
    token: Key
    product: Key
    inputs: tuple[Card, ...]
    positions: tuple[int, ...]
    pinned: Key | None
    blocked: str = ""


class Run(Record):
    trial_rule: Literal["break", "wake"] | None = None
    difficulty: Literal["calm", "normal", "hard", "nightmare"] = "calm"
    seed_text: str = ""
    previous_code: str = ""
    creations: int = 0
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
    settled: bool = False
    balance: int = 0
    earned: tuple[str, ...] = ()
    unlocked_now: tuple[str, ...] = ()
    loot_taken: bool = False
    growth: int = 0
    job: Work | None = None
    latest: Fusion | None = None
    forged: dict[str, int] = Field(default_factory=dict)
    offers: tuple[str, ...] = ()
    seeds: int = Field(default=0, ge=0)
    ore: int = Field(default=0, ge=0)
    cards: tuple[Card, ...] = ()
    carried: tuple[Key, ...] = ()
    copies: dict[Key, Key] = Field(default_factory=dict)
    pinned: Key | None = None
    relics: tuple[str, ...] = ()
    hourglasses: int = 0
    draft: Draft | None = None
    wish: Wish | None = None
    cache: dict[str, Draft] = Field(default_factory=dict)


class Profile(Record):
    xp: int = 0
    wins: int = 0
    adventures: int = 0
    memory: tuple[str, ...] = ()
    personality: str = "好奇"
    carry: int = 0
    achievements: tuple[str, ...] = ()
    discoveries: dict[str, tuple[Event, ...]] = Field(default_factory=dict)
    favorites: tuple[str, ...] = ()
    format: Literal[1] = 1
    revision: int = 0
    run: Run = Field(default_factory=Run)
    unlocked: tuple[str, ...] = ()
    bonus_slots: int = 0
    signatures: tuple[Key, ...] = ()
    free_signatures: int = Field(default=0, ge=0, le=3)
    library: tuple[Blueprint, ...] = ()
    lessons: tuple[Strategy, ...] = ()
    active_lesson: str | None = None
    phrases: dict[str, str] = Field(default_factory=dict)
    history: tuple[History, ...] = ()
    ideas: tuple[Draft, ...] = ()
    receipts: dict[str, str] = Field(default_factory=dict)
