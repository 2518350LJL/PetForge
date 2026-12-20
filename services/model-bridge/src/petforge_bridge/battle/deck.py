"""所有入口共享的起手牌。"""

from petforge_bridge.schema.models import Card, Rule


def starter():
    def base(uid, name, element, cost, effects):
        return Card(
            uid=uid,
            version=1,
            source="base",
            rule=Rule(
                name=name,
                element=element,
                energy=cost,
                effects=effects,
                scope="battle",
                constraints=(),
            ),
        )

    return (
        base("pounce", "飞扑", "木", 2, [{"kind": "hit", "amount": 12}]),
        base("wall", "铁壁", "金", 2, [{"kind": "guard", "amount": 11}]),
        base(
            "nap", "赖床", "水", 1, [{"kind": "guard", "amount": 4}, {"kind": "sleep", "turns": 1}]
        ),
    )
