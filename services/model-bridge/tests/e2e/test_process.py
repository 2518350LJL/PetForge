"""启动真正的 Web 和外接助手进程，两个入口都指向用例的独立存档。"""

import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager

import httpx
from playwright.sync_api import expect

from petforge_bridge.battle.run import begin, collect, step
from petforge_bridge.meta.strategies import teach
from petforge_bridge.service import Game

CLIENT = """
import asyncio,json,sys,os
from mcp import StdioServerParameters,ClientSession
from mcp.client.stdio import stdio_client

async def main():
    args=StdioServerParameters(command=sys.executable,
         args=["-X","utf8","-I","-B","-m","petforge_bridge.mcp_server"],
         env={"PETFORGE_DATA":os.environ["PETFORGE_DATA"]})
    async with stdio_client(args) as links,ClientSession(*links) as session:
        await session.initialize()
        task=await session.call_tool("current_wish",{})
        wish=json.loads(task.content[0].text)
        assert wish["name"]=="原路退回"
        result=await session.call_tool("offer_skill",{"token":wish["token"],
            "candidate":{"name":wish["name"],"element":"金","effects":[{"kind":"reflect","percent":50}]}})
        assert not result.isError
        print(result.content[0].text)
asyncio.run(main())
"""


@contextmanager
def real_server():
    app = subprocess.Popen(
        [sys.executable, "-X", "utf8", "-I", "-B", "-m", "petforge_bridge.web"],
        stdout=subprocess.PIPE,
        encoding="utf8",
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    try:
        with ThreadPoolExecutor(1) as pool:
            first = pool.submit(app.stdout.readline)
            try:
                line = first.result(timeout=20)
            except TimeoutError:
                app.terminate()
                raise
        url = re.search(r"http://127\.0\.0\.1:[0-9]+/", line).group()
        # 启动进程打印地址先于监听，连接建立前做有限重试。
        with httpx.Client(transport=httpx.HTTPTransport(retries=4), trust_env=False) as client:
            assert client.get(url).is_success
        yield url
    finally:
        if app.poll() is None:
            app.terminate()
        app.wait(timeout=10)
        app.stdout.close()


def test_server_to_stdio_and_two_real_restarts(browser, isolated_data):
    game = Game()
    p = game.apply(begin, seed=22)
    while not p.run.battle.winner:
        p = game.apply(step)
    game.apply(collect)
    game.apply(teach, name="带着梦", phrase="预告重击才赖床")
    with real_server() as url:
        page = browser.new_page()
        page.goto(url, wait_until="networkidle")
        if page.locator("#opening").is_visible():
            page.keyboard.press("Escape")
        page.get_by_role("button", name="外接助手").click()
        page.locator("#forge-name").fill("原路退回")
        page.locator("#intent").fill("下次实伤反弹一半")
        page.get_by_role("button", name="发给助手").click()
        expect(page.locator(".waiting")).to_be_visible()
        job = subprocess.run(
            [sys.executable, "-X", "utf8", "-I", "-B", "-c", CLIENT],
            capture_output=True,
            encoding="utf8",
            timeout=35,
            check=True,
        )
        assert json.loads(job.stdout)["status"] == "preview"
        expect(page.locator("#proposal")).to_contain_text("50%")
        before = game.read()
        page.close()
    with real_server() as url:
        page = browser.new_page()
        page.goto(url, wait_until="networkidle")
        if page.locator("#opening").is_visible():
            page.keyboard.press("Escape")
        expect(page.locator("#proposal")).to_contain_text("原路退回")
        assert game.read() == before
        page.get_by_role("button", name="确认铸造").click()
        expect(page.locator(".pack-item")).to_contain_text("原路退回")
        p = game.read()
        assert p.run.ore == before.run.ore - 1 and p.run.seeds == before.run.seeds - 1
        assert p.active_lesson == before.active_lesson
        page.close()
    with real_server() as url:
        page = browser.new_page()
        page.goto(url, wait_until="networkidle")
        if page.locator("#opening").is_visible():
            page.keyboard.press("Escape")
        assert game.read() == p
        expect(page.locator(".pack-item")).to_contain_text("原路退回")
        page.get_by_role("button", name="教导", exact=True).click()
        expect(page.locator("#active-lesson")).to_contain_text("赖床")
        page.close()
