import asyncio

import httpx

from petforge_bridge.battle.run import begin
from petforge_bridge.service import Game
from petforge_bridge.web import create_app


def test_practice_can_overlay_an_active_save_but_never_uses_it():
    game = Game()
    before = game.apply(begin, seed=75)
    app = create_app(game)

    async def check():
        base = "http://127.0.0.1"
        async with httpx.AsyncClient(base_url=base, transport=httpx.ASGITransport(app=app)) as c:
            state = (await c.get("/api/state")).json()
            headers = {"Origin": base, "X-Forge": state["nonce"]}

            async def post(op, key, rev, token=None, **data):
                return await c.post(
                    "/api/act",
                    headers={**headers, "X-Practice": token} if token is not None else headers,
                    json={"action": op, "key": key, "revision": rev, "data": data},
                )

            assert not (
                await post("act", "forbidden", before.revision, "", uid="pounce")
            ).is_success
            trial = await post("practice", "try", before.revision, code="PF1-H-22")
            assert trial.is_success, trial.text
            data = trial.json()
            access = data["practice"]
            assert data["expedition"]["difficulty"] == "hard"
            assert data["expedition"]["code"] == "PF1-H-22"
            assert data["run"]["seeds"] == 0 and data["run"]["ore"] == 0
            moved = await post("act", "try1", data["revision"], access, uid="pounce")
            assert moved.is_success and moved.json()["battle"]["step"] == 1
            assert (await c.get("/api/state")).json()["battle"]["step"] == 0
            assert (await c.get("/api/state", headers={"X-Practice": access})).json()["battle"][
                "step"
            ] == 1
            p = moved.json()
            for action in ("configure", "recover", "offline"):
                assert not (await post(action, "x", p["revision"], access)).is_success
            assert not (
                await post("forge", "x", p["revision"], access, source="cloud", name="x")
            ).is_success
            assert (await post("leave", "close", p["revision"], access)).is_success
            assert not (await post("act", "bad", before.revision, access, uid="pounce")).is_success
            assert game.read() == before

    asyncio.run(check())
