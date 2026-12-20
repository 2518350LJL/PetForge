import pytest

from petforge_bridge.compiler.api import cancel, confirm, offer
from petforge_bridge.schema.models import Proposal
from petforge_bridge.schema.profile import Profile, Run
from petforge_bridge.service import Game


def game():
    g = Game()
    g.apply(lambda _: Profile(run=Run(phase="camp", seeds=6, ore=30)))
    return g


def test_same_guard_never_bypasses_price_or_bounds():
    from petforge_bridge.compiler.routes import forge

    g = game()
    quotes = []
    data = {"name": "盾", "element": "水", "effects": [{"kind": "guard", "amount": 999}]}
    for source in ["manual", "external", "cloud"]:
        g.apply(
            forge,
            token=source,
            source=source,
            name="盾",
            manual=data if source == "manual" else None,
        )
        if source != "manual":
            g.apply(offer, source, Proposal(**data), origin=source)
        quotes.append(g.read().run.draft.quote)
        g.apply(cancel, source)
    assert quotes[0] == quotes[1] == quotes[2] and quotes[0].notes
    assert not g.read().run.cards and g.read().run.ore == 30


def test_reroll_reopen_negotiate_and_technical_retry():
    from petforge_bridge.compiler.routes import forge, negotiate, reroll

    g = game()
    first = g.apply(forge, source="template", token="first", name="", invited=True)
    assert first.run.draft and first.run.ore == 30
    g.apply(cancel, "first")
    again = g.apply(forge, source="template", token="again", name="", invited=True)
    assert again.run.draft.raw == first.run.draft.raw
    second = g.apply(reroll, "again", new_token="again2")
    assert second.run.ore == 29 and second.run.seeds == 6
    assert second.run.draft.raw != first.run.draft.raw
    assert Game().read() == second
    g.apply(cancel, "again2")
    same = g.apply(forge, source="template", token="same", name="", invited=True)
    assert same.run.ore == 29 and same.run.draft.raw == second.run.draft.raw
    g.apply(cancel, "same")
    g.apply(forge, source="external", token="ext", name="落月")
    raw = Proposal(name="落月", element="火", effects=[{"kind": "hit", "amount": 42}])
    d = g.apply(offer, "ext", raw)
    assert (
        g.apply(negotiate, "ext", cost="blood", element="木").run.draft.quote != d.run.draft.quote
    )
    assert g.read().run.ore == 29
    g.apply(reroll, "ext", new_token="again3")
    assert g.apply(cancel, "again3", "timeout").run.ore == 29
    p = g.apply(forge, source="external", token="ext2", name="落月")
    assert p.run.draft.raw == raw
    assert g.apply(confirm, "ext2").run.cards


def test_intent_only_manual_complex_and_malformed():
    from petforge_bridge.compiler.routes import forge

    g = game()
    with pytest.raises(ValueError):
        g.apply(forge, token="bad", source="manual", name="有问题")
    raw = {
        "name": "惊醒",
        "element": "火",
        "effects": [{"kind": "sleep", "turns": 1}, {"kind": "wake_hit", "amount": 8}],
    }
    before = g.apply(forge, token="ok", source="manual", name="惊醒", manual=raw)
    assert len(before.run.draft.quote.rule.effects) == 2
    assert g.apply(confirm, "ok").run.cards[0].source == "manual"
    assert (
        g.apply(
            forge, token="next", source="external", name="大火", intent="重击时反击"
        ).run.wish.intent
        == "重击时反击"
    )


def test_opt_in_web_route_and_deduplicated_background_send():
    import asyncio

    import httpx

    from petforge_bridge.llm.cloud import Cloud
    from petforge_bridge.web import create_app

    g = game()
    calls = []

    def stub(req):
        calls.append(req)
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": '{"name":"喵","element":"水","effects":[{"kind":"heal","amount":5}]}'
                        }
                    }
                ],
                "usage": {"total_tokens": 19},
            },
        )

    provider = Cloud(transport=httpx.MockTransport(stub))
    app = create_app(g, cloud=provider)

    async def run():
        base = "http://127.0.0.1"
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url=base
        ) as client:

            async def state():
                return (await client.get("/api/state")).json()

            initial = await state()

            async def post(action, token, **data):
                response = await client.post(
                    "/api/act",
                    json={
                        "action": action,
                        "data": data,
                        "revision": initial["revision"],
                        "key": token,
                    },
                    headers={"Origin": base, "X-Forge": initial["nonce"]},
                )
                assert "private-test" not in response.text
                return response

            assert (
                await post(
                    "configure",
                    "cfg",
                    endpoint="https://provider.example/v1",
                    model="chat",
                    key="private-test",
                    limit=1,
                    consent=True,
                )
            ).is_success
            assert not calls
            for _ in range(2):
                assert (await post("forge", "r1", source="cloud", name="晚安")).is_success
            after = await state()
            assert after["run"]["draft"]["quote"]["rule"]["name"] == "晚安"
            assert after["cloud"]["tokens"] == 19 and len(calls) == 1
            assert "private-test" not in str(after)

    asyncio.run(run())
    assert b"private-test" not in g.store.path.read_bytes()
