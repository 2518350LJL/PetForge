import pytest

from petforge_bridge.schema.models import Proposal


def propose(*effects, **kwargs):
    return Proposal(name="测试炮", element="火", effects=effects, **kwargs)


def test_choice_of_costs_and_recheck():
    from petforge_bridge.compiler.balance import assess
    from petforge_bridge.schema.limits import score

    raw = propose({"kind": "hit", "amount": 999})
    limit = assess(raw)
    blood = assess(raw, "blood")
    assert limit.rule != blood.rule
    assert limit.rule.effects[0].amount <= 45
    assert limit.notes and any("999" in n for n in limit.notes)
    assert any(c.kind == "uses" for c in limit.rule.constraints)
    assert any(c.kind == "blood" for c in blood.rule.constraints)
    assert limit.price > 0 and limit.power <= limit.budget and blood.power <= blood.budget
    assert score(limit.rule) == (limit.power, limit.budget)
    assert len(assess(propose({"kind": "hit", "amount": 36}, energy=1)).notes) > 0


def test_conflicts_cannot_be_bought_and_ordinary_clamp_is_not_a_trophy():
    from petforge_bridge.compiler.balance import assess

    for effects in [
        ({"kind": "sleep", "turns": 1}, {"kind": "wake"}),
        ({"kind": "guard", "amount": 9}, {"kind": "guard", "amount": 9}),
    ]:
        with pytest.raises(ValueError):
            assess(propose(*effects))
    with pytest.raises(ValueError):
        assess(propose({"kind": "energy", "amount": 5}, scope="run"))
    with pytest.raises(ValueError):
        assess(
            propose(
                {"kind": "wake"},
                constraints=[
                    {"kind": "when", "condition": "low"},
                    {"kind": "when", "condition": "third"},
                ],
            )
        )
    small = assess(propose({"kind": "guard", "amount": -8}))
    assert small.rule.effects[0].amount == 1 and small.notes and not small.rare


@pytest.mark.parametrize("amount", range(2, 62, 3))
def test_twenty_distinct_power_samples(amount):
    from petforge_bridge.compiler.balance import assess

    result = assess(propose({"kind": "hit", "amount": amount}, energy=1))
    assert result.power <= result.budget
    if amount > 16:
        assert result.notes
