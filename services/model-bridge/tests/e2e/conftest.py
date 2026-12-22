"""每个用例启动独立回环服务和全新浏览器上下文，绝不使用玩家档。"""

import os
import socket
import threading
import time
from pathlib import Path

import pytest
import uvicorn
from playwright.sync_api import sync_playwright

from petforge_bridge.service import Game


def pytest_configure(config):
    config.addinivalue_line("markers", "no_guide: 用例测的是不带首战引导的路径")


@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as driver:
        channel = os.environ.get("PETFORGE_BROWSER")
        if not channel and not Path(driver.chromium.executable_path).exists():
            channel = "chrome"
        instance = driver.chromium.launch(
            headless=True, channel=channel, args=["--disable-background-networking"]
        )
        yield instance
        instance.close()


@pytest.fixture
def web_game(isolated_data, request):
    game = Game()
    if hasattr(request, "param"):
        from petforge_bridge.schema.profile import Run

        game.apply(lambda p: p.model_copy(update={"run": Run(uid="rehearsal", seed=request.param)}))
    return game


@pytest.fixture
def site(web_game):
    from petforge_bridge.web import create_app

    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        server = uvicorn.Server(
            uvicorn.Config(create_app(web_game), log_level="error", access_log=False)
        )
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            deadline = time.monotonic() + 12
            while not server.started:
                if time.monotonic() >= deadline or not thread.is_alive():
                    pytest.fail("回环服务未启动")
                time.sleep(0.03)
            yield f"http://127.0.0.1:{port}"
        finally:
            server.should_exit = True
            thread.join(timeout=8)
            assert not thread.is_alive()


@pytest.fixture
def page(browser, site, request):
    page = browser.new_page(viewport={"width": 1440, "height": 900}, locale="zh-CN")
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on(
        "request", lambda req: errors.append("非本机请求") if not req.url.startswith(site) else None
    )
    page.set_default_timeout(4000)
    query = "?guide=off" if request.node.get_closest_marker("no_guide") else ""
    page.goto(site + query, wait_until="networkidle")
    if page.locator("#opening").is_visible():
        page.keyboard.press("Escape")
    yield page
    page.context.close()
    assert not errors, errors
