"""可复现的三战演示，始终使用临时档，不会接管玩家对局。"""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from petforge_bridge.battle.run import TUTORIAL, begin, collect, foe_info, step
from petforge_bridge.compiler.api import confirm
from petforge_bridge.compiler.fallback import choose, templates
from petforge_bridge.service import Game
from petforge_bridge.storage.json_store import ROOT, JsonStore


def match(game, p, manual=None):
    while p.run.battle.actor != "end":
        b = p.run.battle
        command = manual if b.actor == "pet" and not b.step and manual else "auto"
        p = game.apply(step, command)
    return game.apply(collect)


def summarize(b):
    return {
        "foe": b.foe.name,
        "winner": b.winner,
        "pet_hp": b.pet.hp,
        "foe_hp": b.foe.hp,
        "turns": b.turn,
        "used": [e.source for e in b.events if e.kind == "cast"],
        "events": [e.model_dump() for e in b.events],
    }


def demo(game: Game, seed=22, name="借你一爪", recipe=7, element="水", difficulty="calm"):
    p = game.apply(begin, code=str(seed), length=3, difficulty=difficulty)
    start = perf_counter()
    forged = 0
    elapsed = 0.0
    uid = None
    while p.run.phase != "end":
        p = match(game, p, uid if p.run.cleared == 1 else None)
        if p.run.phase == "end":
            break
        if p.run.cleared == 1:
            crafting = perf_counter()
            game.apply(choose, recipe, name, token="demo", element=element)
            p = game.apply(confirm, "demo")
            uid = p.run.cards[-1].uid
            forged += 1
            elapsed += perf_counter() - crafting
        p = game.apply(begin)
    return {
        "seed": seed,
        "fights": len(p.run.reports),
        "outcome": p.run.battle.winner,
        "reports": [summarize(b) for b in p.run.reports],
        "creations": forged,
        "card": p.library[0].card.rule.model_dump(mode="json") if p.library else None,
        "boss": foe_info(p.run.route[-1])["name"],
        "stars": p.run.stars,
        "battle_seconds": perf_counter() - start - elapsed,
        "forge_seconds": elapsed,
    }


def render(result, name):
    print(f"PetForge · 三战试炼 · 种子 {result['seed']}")
    for i, fight in enumerate(result["reports"]):
        if i == 0:
            print(TUTORIAL[0])
        if i == 1:
            print(*TUTORIAL[1:], sep="\n")
            rule = result["card"]
            effect = rule["effects"][0]
            print(
                f"模板造卡「{name}」· {rule['element']} · {rule['energy']} 能量 · "
                f"{effect['kind']} {effect.get('amount', effect.get('percent', effect.get('turns')))}"
                f" · {rule['constraints']}"
            )
        print(f"第 {i + 1} 战  {fight['foe']}  {fight['turns']} 回合")
        for event in fight["events"]:
            if event["kind"] in ("hit", "damage", "basic", "reflect", "absorb"):
                target = "瞌睡猫" if event["target"] == "pet" else fight["foe"]
                print(
                    f"  {event['turn']}  {event['source']} → {target}  "
                    f"{event['before']} → {event['after']}  {event['text']}"
                )
    print("通关" if result["outcome"] == "pet" else "战败", result["stars"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", default="22")
    parser.add_argument(
        "--difficulty", choices=("calm", "normal", "hard", "nightmare"), default="calm"
    )
    parser.add_argument("--name", default="借你一爪")
    parser.add_argument("--recipe", type=int, default=7, choices=range(len(templates())))
    parser.add_argument("--element", choices=tuple("金木水火土"), default="水")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    directory = ROOT / "data" / "isolated-test"
    directory.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=directory) as path:
        result = demo(
            Game(JsonStore(Path(path))),
            args.seed,
            args.name,
            args.recipe,
            args.element,
            args.difficulty,
        )
    if args.json:
        print(json.dumps(result, ensure_ascii=False))
    else:
        render(result, args.name)


if __name__ == "__main__":
    main()
