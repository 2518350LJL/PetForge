import pytest

from petforge_bridge.service import Game


def test_three_matches_and_one_craft():
    from petforge_bridge.cli import demo

    result = demo(Game(), seed=22, name="借你一爪")
    assert result["fights"] == 3 and result["outcome"] == "pet"
    assert len(result["reports"]) == 3 and result["boss"] == result["reports"][-1]["foe"]
    assert "借你一爪" in result["reports"][1]["used"]
    assert result["creations"] == 1
    assert result["battle_seconds"] > 0 and result["forge_seconds"] > 0


def test_star_contrast_and_loss():
    from petforge_bridge.battle.run import begin, collect, stars, step

    assert stars(50, 60, 4) > stars(3, 60, 21) >= 1
    g = Game()
    p = g.apply(begin, seed=17, length=3)
    for _ in range(350):
        if p.run.phase == "end":
            break
        if p.run.phase == "camp":
            p = g.apply(begin)
        elif p.run.battle.actor == "end":
            p = g.apply(collect)
        else:
            p = g.apply(step, "wait" if p.run.battle.actor == "pet" else "auto")
    assert p.run.phase == "end" and p.run.battle.winner == "foe"
    assert p.run.cleared < 3
    with pytest.raises(ValueError):
        g.apply(collect)
