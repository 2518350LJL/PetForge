import pytest
from fixtures.forge import ids, pair


@pytest.mark.parametrize("mode,count", [("evolve", 2), ("focus", 1), ("regular", 3), ("chaos", 0)])
def test_proposals_are_immutable_versioned_and_free(mode, count):
    from petforge_bridge.compiler.fusion import plan

    p = pair()
    materials = ids(p)[:1] if mode == "evolve" else ids(p)
    updated = plan(p, token="job", mode=mode, materials=materials)
    job = updated.run.job
    assert len(job.choices) == count
    assert job == plan(p, token="job", mode=mode, materials=materials).run.job
    assert updated.run.ore == p.run.ore and ids(updated) == ids(p) and updated.library == p.library
    assert job.materials == materials
    if mode == "focus":
        assert job.choices[0].rule.effects[0].kind == "guard"
        assert job.choices[0].rule.effects[1].kind == "hit"
    if mode == "regular":
        assert len({q.rule.effects for q in job.choices}) == 3


def test_invalid_material_or_technical_failure_does_not_consume_assets(monkeypatch):
    from petforge_bridge.compiler import fusion
    from petforge_bridge.service import Game

    g = Game()
    p = g.apply(lambda _: pair())
    a, b = ids(p)
    for materials in [(a, a), (b, "other"), (a,)]:
        with pytest.raises(ValueError):
            g.apply(fusion.plan, token="bad", mode="regular", materials=materials)

    def broken(*args, **kwargs):
        raise RuntimeError("network")

    monkeypatch.setattr(fusion, "assess", broken)
    pending = g.apply(fusion.plan, token="fail", mode="chaos", materials=(a, b))
    assert pending.run.ore == p.run.ore and not pending.run.job.choices
    with pytest.raises(RuntimeError):
        g.apply(fusion.complete, "fail", 0, True)
    assert g.read() == pending


def test_chaos_reveals_only_on_acceptance_and_survives_reload():
    from petforge_bridge.compiler.fusion import complete as commit
    from petforge_bridge.compiler.fusion import plan
    from petforge_bridge.presenter import present
    from petforge_bridge.service import Game

    g = Game()
    p = g.apply(lambda _: pair(5))
    g.apply(plan, token="risk", mode="chaos", materials=ids(p))
    display = present(Game().read())["job"]
    assert not Game().read().run.job.choices
    assert display["mode"] == "chaos" and not display.get("choices") and "failed" not in display
    with pytest.raises(ValueError):
        g.apply(commit, "risk", 0, accept=False)
    result = g.apply(commit, "risk", 0, accept=True)
    assert result.library[-1].parents == ids(p)
    assert result.run.ore < p.run.ore and len(result.run.cards) == 1
    assert g.apply(commit, "risk", 0, accept=True) == result
