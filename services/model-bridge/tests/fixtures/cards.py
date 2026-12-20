from petforge_bridge.schema.models import Card, Proposal


def card(
    *effects, uid="stone", name="青石", energy=2, element="土", constraints=(), scope="battle"
):
    raw = Proposal(
        name=name,
        element=element,
        effects=effects,
        energy=energy,
        scope=scope,
        constraints=constraints,
    )
    return Card(uid=uid, version=1, source="manual", rule=raw.model_dump())


def mirror():
    return card({"kind": "reflect", "percent": 50}, uid="mirror", name="半面镜")
