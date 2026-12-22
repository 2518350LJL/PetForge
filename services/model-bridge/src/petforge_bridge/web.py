"""仅在回环地址提供 PetForge。所有变更携带同源校验和请求回执。"""

import argparse
import json
import re
import secrets
import socket
import threading
import webbrowser
from pathlib import Path

import uvicorn
from fastapi import BackgroundTasks, FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import Field, ValidationError
from starlette.concurrency import run_in_threadpool

from petforge_bridge.battle.control import update_control
from petforge_bridge.battle.run import begin, collect, step
from petforge_bridge.compiler.api import cancel, confirm
from petforge_bridge.compiler.blueprints import reproduce
from petforge_bridge.compiler.fallback import choose
from petforge_bridge.compiler.fusion import complete, plan
from petforge_bridge.compiler.routes import complete_cloud, forge, negotiate, reroll
from petforge_bridge.llm.cloud import Cloud
from petforge_bridge.meta.progress import favorite, take
from petforge_bridge.meta.settlement import bind, discard_plan, pin, release, restart, undo
from petforge_bridge.meta.strategies import prepare, select, teach
from petforge_bridge.meta.workbench import inscribe
from petforge_bridge.practice import PracticePool
from petforge_bridge.presenter import battle_view, present, preview
from petforge_bridge.schema.actions import validate_action
from petforge_bridge.schema.models import Key, Record
from petforge_bridge.service import Game
from petforge_bridge.storage.json_store import CorruptSave

ASSETS = Path(__file__).with_name("webui")
CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; "
    "base-uri 'none'; form-action 'none'; object-src 'none'"
)


class Command(Record):
    action: Key
    key: Key
    revision: int = Field(ge=0, strict=True)
    data: dict = Field(default_factory=dict)


def perform(game, cmd):
    op = cmd.action
    d = cmd.data
    if op == "preview":
        p = game.read()
        if p.revision != cmd.revision:
            raise ValueError("战场已经变化，请重选技能")
        return {"preview": preview(p, d["uid"])}, False
    if op == "test_lesson":
        return {"lesson": prepare(game.read(), **d).model_dump(mode="json")}, False
    if op == "report":
        r = game.read().run
        if d["index"] >= len(r.reports):
            raise ValueError("找不到这场战报")
        return {"report": battle_view(r.reports[d["index"]])}, False
    actions = {
        "start": (begin, (), d),
        "inscribe": (inscribe, (), d),
        "restart": (restart, (), {}),
        "plan": (plan, (), {"token": cmd.key, **d}),
        "commit": (complete, (), d),
        "discard": (discard_plan, (), d),
        "take": (take, (), d),
        "teach": (teach, (), d),
        "select_lesson": (select, (), d),
        "favorite": (favorite, (), d),
        "undo": (undo, (), d),
        "copy": (reproduce, (), d),
        "bind": (bind, (), d),
        "release": (release, (), d),
        "pin": (pin, (), d),
        "forge": (forge, (), {"token": cmd.key, **d}),
        "negotiate": (negotiate, (), d),
        "reroll": (reroll, (), {"new_token": cmd.key, **d}),
        "act": (step, (d.get("uid", "auto"),), {}),
        "collect": (collect, (), {}),
        "control": (update_control, (d,), {}),
        "template": (
            choose,
            (d.get("index"), d.get("name", "")),
            {"token": cmd.key, "element": d.get("element"), "concession": d.get("cost", "limit")},
        ),
        "confirm": (confirm, (d.get("token"),), {}),
        "cancel": (cancel, (d.get("token"),), {}),
    }
    if op not in actions:
        raise ValueError("未知操作")
    fn, args, kwargs = actions[op]
    profile, fresh = game.submit(fn, *args, **kwargs, expected=cmd.revision, receipt=cmd.key)
    return present(profile), fresh


async def read_body(request: Request):
    if request.headers.get("content-type", "").split(";")[0] != "application/json":
        raise ValueError("只接受 JSON 指令")
    body = b""
    async for block in request.stream():
        if len(body) + len(block) > 32768:
            raise ValueError("请求过大")
        body += block
    command = Command.model_validate_json(body)
    return command.model_copy(update={"data": validate_action(command.action, command.data)})


def failure(message, status=400):
    return JSONResponse({"error": message}, status_code=status)


def create_app(game=None, cloud=None):
    cloud = cloud or Cloud()
    auth_receipts = set()
    practice = PracticePool()
    game = game or Game()
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    nonce = secrets.token_hex(24)

    @app.middleware("http")
    async def protect(request: Request, call_next):
        host = request.headers.get("host", "")
        if not re.fullmatch(r"(127\.0\.0\.1|localhost)(:\d{1,5})?", host):
            return failure("仅本机访问", 403)
        if "x-practice" in request.headers and not request.headers.get("x-practice", "").strip():
            return failure("演练标识无效", 403)
        if request.method == "POST" and (
            request.headers.get("origin") != "http://" + host
            or request.headers.get("x-forge") != nonce
        ):
            return failure("页面已过期，请重新打开游戏", 403)
        response = await call_next(request)
        response.headers.update(
            {
                "Content-Security-Policy": CSP,
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
                "Referrer-Policy": "no-referrer",
                "Cross-Origin-Resource-Policy": "same-origin",
            }
        )
        return response

    @app.get("/")
    def home():
        return FileResponse(ASSETS / "index.html")

    @app.get("/api/state")
    def state(request: Request):
        token = request.headers.get("x-practice", "")
        if token:
            try:
                return {"nonce": nonce, "practice": token, **present(practice.find(token).read())}
            except ValueError as exc:
                return failure(str(exc), 409)
        try:
            return {"nonce": nonce, "cloud": cloud.summary(), **present(game.read())}
        except CorruptSave as exc:
            return {"nonce": nonce, "damaged": str(exc)}
        except OSError:
            return failure("暂时无法读取档案，请检查存档目录", 503)

    @app.post("/api/act")
    async def act(request: Request, background: BackgroundTasks):
        try:
            cmd = await read_body(request)
            token = request.headers.get("x-practice", "")
            if cmd.action == "leave":
                practice.leave(token)
                return {"left": True}
            if token:
                return await run_in_threadpool(practice.perform, token, cmd, perform)
            if cmd.action == "practice":
                return await run_in_threadpool(practice.create, cmd.data)
            if cmd.action == "recover":
                await run_in_threadpool(game.store.recover)
                return await run_in_threadpool(state, request)
            if cmd.action in ("configure", "offline"):
                if cmd.key not in auth_receipts:
                    if cmd.action == "configure":
                        cloud.configure(**cmd.data)
                    else:
                        cloud.off()
                    auth_receipts.add(cmd.key)
                return await run_in_threadpool(state, request)
            ticket = cloud.generation()
            result, fresh = await run_in_threadpool(perform, game, cmd)
            if cmd.action in {"forge", "reroll"}:
                wish = result["run"]["wish"]
                # 重放回执和刷新页面不能触发第二笔调用。同一个 token 只安排一次。
                if (
                    wish
                    and wish["source"] == "cloud"
                    and cmd.key == wish["token"]
                    and not result["run"]["draft"]
                    and fresh
                ):
                    background.add_task(complete_cloud, game, cloud, cmd.key, ticket)
            return {**result, "cloud": cloud.summary()}
        except (ValidationError, TypeError, KeyError, AttributeError, json.JSONDecodeError):
            return failure("输入格式不匹配，请检查名称、效果和数值")
        except ValueError as exc:
            return failure(str(exc), 409)
        except CorruptSave as exc:
            return failure(str(exc), 409)
        except OSError:
            return failure("写入未完成，请检查本机磁盘后重试", 503)

    app.mount("/art", StaticFiles(directory=ASSETS), name="art")
    return app


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args()
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", args.port))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}/"
        print(f"PetForge · {url}  (Ctrl+C 退出)", flush=True)
        server = uvicorn.Server(
            uvicorn.Config(create_app(), log_level="warning", access_log=False, proxy_headers=False)
        )
        if args.open:
            threading.Timer(0.6, webbrowser.open, args=(url,)).start()
        server.run(sockets=[sock])


if __name__ == "__main__":
    main()
