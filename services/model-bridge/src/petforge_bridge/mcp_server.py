"""受邀助手的本机 stdio 接口，只可读当前愿望并交付候选。"""

from mcp.server.fastmcp import FastMCP
from pydantic import ValidationError

from petforge_bridge.compiler.api import offer
from petforge_bridge.meta.progress import snapshot
from petforge_bridge.schema.models import Proposal
from petforge_bridge.service import Game


def classify(exc: Exception) -> str:
    if isinstance(exc, TimeoutError):
        return "timeout"
    if isinstance(exc, ConnectionError):
        return "offline"
    if isinstance(exc, ValidationError):
        return "invalid"
    return "rejected"


def bridge(game: Game) -> FastMCP:
    server = FastMCP("PetForge", instructions="仅提交结构化的技能候选，由玩家在本机确认。")

    @server.tool()
    def current_wish() -> dict:
        """获取玩家主动发给外接助手的这次请求。没有请求时不展示任何存档。"""
        profile = game.read()
        wish = profile.run.wish
        if (
            not wish
            or wish.source != "external"
            or profile.run.phase != "camp"
            or profile.run.draft
        ):
            return {"status": "idle"}
        return {
            "token": wish.token,
            "name": wish.name,
            "intent": wish.intent,
            "invited": wish.invited,
            "allowed": snapshot(profile).opened,
        }

    @server.tool()
    def offer_skill(token: str, candidate: Proposal) -> dict:
        """按当前愿望提交一份候选。系统独立估价，无法直接确认、扣费或写牌。"""
        try:
            result = game.apply(offer, token, candidate, origin="external", model="MCP")
        except ValueError as exc:
            return {"status": classify(exc)}
        return {"status": "preview", "missing": result.run.draft.missing}

    return server


if __name__ == "__main__":
    bridge(Game()).run(transport="stdio")
