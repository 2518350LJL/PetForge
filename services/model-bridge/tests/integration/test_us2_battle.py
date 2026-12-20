import pytest

from petforge_bridge.battle.engine import cast, equip, receive
from petforge_bridge.compiler.api import confirm, offer, request
from petforge_bridge.schema.models import Proposal
from petforge_bridge.schema.profile import Profile, Run
from petforge_bridge.service import Game


def test_confirmed_rules_and_no_inference(monkeypatch):
    calls = []
    from petforge_bridge.compiler import api

    g = Game()
    g.apply(lambda p: Profile(run=Run(phase="camp", seeds=2, ore=20)))
    for token, effect in [
        ("力", {"kind": "attack", "amount": 3}),
        ("镜", {"kind": "reflect", "percent": 50}),
    ]:
        g.apply(request, token, "", token="a" + str(len(g.read().library)), source="external")
        key = g.read().run.wish.token
        raw = Proposal(
            name=token,
            element="土",
            energy=1 if token == "力" else 2,
            constraints=[{"kind": "uses", "count": 1}],
            effects=[effect],
        )
        state = g.apply(offer, key, raw, origin="external")
        with pytest.raises(ValueError):
            equip([state.run.draft])
        g.apply(confirm, key)
    monkeypatch.setattr(api, "offer", lambda *a, **k: calls.append(1))
    import socket

    import httpx

    for owner, method in [
        (socket.socket, "connect"),
        (httpx.Client, "send"),
        (httpx.AsyncClient, "send"),
    ]:
        monkeypatch.setattr(owner, method, lambda *a, **k: calls.append(1))
    attack, mirror = g.read().run.cards
    b = equip([attack, mirror])
    improved = cast(b, attack.uid)
    assert improved.pet.attack == b.pet.attack + 3
    assert any(e.uid == attack.uid and e.amount == 3 for e in improved.events)
    with pytest.raises(ValueError, match="次数"):
        cast(improved, attack.uid)
    hit = receive(cast(b, mirror.uid), 8)
    assert hit.foe.hp == b.foe.hp - 4 and hit.events[-1].uid == mirror.uid
    assert not calls
