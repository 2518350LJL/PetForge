"""难度只改变敌方数值和招式节奏。首战留给教学，沿用旧对手。"""

from petforge_bridge.schema.battle import Fighter, Move
from petforge_bridge.schema.expedition import LEVELS


def opponent(run, entry):
    level = run.difficulty if run.cleared else "calm"
    tune = LEVELS[level]
    hp = (entry["hp"] * tune["hp"] + 99) // 100
    fields = {k: v for k, v in entry.items() if k not in ("key", "moves", "hp")}
    fighter = Fighter(**fields, hp=hp, max_hp=hp)
    moves = tuple(Move.model_validate(m) for m in entry["moves"])
    danger = next((i for i, m in enumerate(moves) if m.threat), 0)
    if level == "nightmare":
        moves = moves[danger:] + moves[:danger]
    elif level == "hard" and danger > 1:
        moves = (moves[0], moves[danger], *moves[1:danger], *moves[danger + 1 :])
    return fighter, moves, level


def fury(b):
    tuning = LEVELS[b.level]
    return max(0, b.turn - tuning["fury"] + 1) * tuning["ramp"]


def strike_power(b):
    tuning = LEVELS[b.level]
    value = b.foe.attack + b.intent.power
    return max(1, (value * tuning["force"] + 50) // 100 + fury(b) - b.pet.defense)
