import pytest


@pytest.mark.parametrize("style", ["dream", "guard", "alarm", "auto"])
def test_strategy_results_replay_at_all_speeds(style):
    from petforge_bridge.simulate import trial

    first = trial(22, style, verify=True)
    assert first["verified"] and first["fights"] >= 2
    assert first == trial(22, style, verify=True)
    assert first["victory"] == int(first["fights"] == 4 and first["rounds"][-1]["result"] == "pet")
    assert all(1 <= row["turns"] <= 32 for row in first["rounds"])
    assert sum(row["energy"] for row in first["rounds"]) > 0


def test_pressure_never_carries_an_unbounded_chain():
    from petforge_bridge.simulate import stress

    for n in range(12):
        assert stress(n)["turns"] <= 32
