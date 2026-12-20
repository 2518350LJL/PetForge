import pytest


def test_raw_card_cannot_bypass_balancing():
    from petforge_bridge.schema.models import Card

    with pytest.raises(ValueError, match="代价"):
        Card(
            uid="fake",
            version=1,
            source="manual",
            rule={
                "name": "无限闪",
                "energy": 1,
                "scope": "battle",
                "element": "金",
                "effects": [{"kind": "hit", "amount": 42}],
                "constraints": [],
            },
        )
