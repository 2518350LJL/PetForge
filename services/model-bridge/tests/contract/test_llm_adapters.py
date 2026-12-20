import asyncio

import pytest
from pydantic import ValidationError


def test_external_task_no_secrets_and_no_confirmation(monkeypatch):
    from petforge_bridge.compiler.api import request
    from petforge_bridge.mcp_server import bridge
    from petforge_bridge.schema.profile import Profile, Run
    from petforge_bridge.service import Game

    monkeypatch.setenv("PETFORGE_CLOUD_KEY", "sensitive-value")
    game = Game()
    game.apply(lambda p: Profile(run=Run(phase="camp", seeds=1, ore=12)))
    game.apply(request, "火焰护盾", "反弹一半", token="task", source="external")
    server = bridge(game)

    async def check():
        tools = await server.list_tools()
        assert {t.name for t in tools} == {"current_wish", "offer_skill"}
        result = await server.call_tool("current_wish", {})
        assert "sensitive-value" not in str(result) and "task" in str(result)
        proposal = {
            "name": "火焰护盾",
            "element": "火",
            "effects": [{"kind": "reflect", "percent": 50}],
        }
        await server.call_tool("offer_skill", {"token": "task", "candidate": proposal})
        return game.read()

    state = asyncio.run(check())
    assert state.run.draft.source == "external" and not state.run.cards and state.run.ore == 12


def test_disconnect_timeout_malformed_and_expired_are_distinct():
    from petforge_bridge.mcp_server import classify
    from petforge_bridge.schema.models import Proposal

    assert classify(TimeoutError()) == "timeout"
    assert classify(ConnectionError()) == "offline"
    with pytest.raises(ValidationError) as bad:
        Proposal.model_validate({"script": "fake"})
    assert classify(bad.value) == "invalid"
    assert classify(ValueError("过期")) == "rejected"
