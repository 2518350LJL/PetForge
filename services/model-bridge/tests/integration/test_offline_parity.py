"""相同能力、资源与输入在不同入口下的公平对照。"""

import pytest

from petforge_bridge.compiler.api import cancel, confirm, offer
from petforge_bridge.compiler.routes import forge
from petforge_bridge.llm.cloud import Cloud
from petforge_bridge.schema.models import Proposal
from petforge_bridge.schema.profile import Profile, Run
from petforge_bridge.service import Game


@pytest.mark.parametrize(
    "kind,values",
    [("guard", {"amount": 10}), ("guard", {"amount": 999}), ("dream", {"percent": 200})],
)
def test_identical_valid_out_of_range_and_locked_proposals(kind, values):
    p = Profile(run=Run(phase="camp", ore=8, seeds=1))
    raw = Proposal(name="同步", element="火", effects=[{"kind": kind, **values}])
    quotes = []
    for source in ("external", "cloud", "manual"):
        waiting = forge(
            p, token="same", name="同步", source=source, manual=raw if source == "manual" else None
        )
        ready = waiting if source == "manual" else offer(waiting, "same", raw, origin=source)
        quotes.append(ready.run.draft.quote)
        if kind == "dream":
            assert ready.run.draft.missing == ("dream",)
            with pytest.raises(ValueError, match="解锁"):
                confirm(ready, "same")
            assert cancel(ready, "same").run.ore == 8
        else:
            assert confirm(ready, "same").run.ore == 8 - quotes[0].price
    assert quotes[0] == quotes[1] == quotes[2]


def test_connected_and_disconnected_manual_creation_and_teaching_do_not_infer(isolated_data):
    import asyncio

    import httpx

    from petforge_bridge.storage.json_store import JsonStore
    from petforge_bridge.web import create_app

    requests = []

    async def case(enabled):

        def unexpected(req):
            requests.append(req)
            return httpx.Response(503)

        adapter = Cloud(transport=httpx.MockTransport(unexpected))
        if enabled:
            adapter.configure("https://provider.example/v1", "demo", "fake-only", 1, consent=True)
        store = JsonStore(isolated_data / str(int(enabled)))
        game = Game(store)
        game.apply(lambda _: Profile(run=Run(phase="camp", ore=9, seeds=2)))
        transport = httpx.ASGITransport(app=create_app(game, adapter))
        async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1") as client:
            auth = (await client.get("/api/state")).json()

            async def command(action, key, **data):
                output = await client.post(
                    "/api/act",
                    headers={"Origin": "http://127.0.0.1", "X-Forge": auth["nonce"]},
                    json={
                        "action": action,
                        "key": key,
                        "revision": game.read().revision,
                        "data": data,
                    },
                )
                assert output.is_success, output.text
                return output.json()

            preview = await command(
                "forge",
                "f",
                name="试试",
                source="manual",
                manual={
                    "name": "试试",
                    "element": "水",
                    "effects": [{"kind": "guard", "amount": 8}],
                },
            )
            cost = preview["run"]["draft"]["quote"]["price"]
            confirmed = await command("confirm", "c", token="f")
            ident = confirmed["run"]["pinned"]
            cmd = await command(
                "teach", "lesson", name="开场", orders=[{"uid": ident, "when": "opening"}]
            )
            assert cmd["run"]["ore"] == confirmed["run"]["ore"] == 9 - cost
            assert cmd["cloud"]["calls"] == 0
        current = Game(store).read()
        assert current.run.cards[0].source == "manual" and current.lessons[-1].source == "manual"
        return current.run.cards[0].rule, current.run.ore, current.run.seeds

    assert asyncio.run(case(False)) == asyncio.run(case(True))
    assert not requests
