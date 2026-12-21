"""黑场、题辞、署名、过渡、跳过和存档隔离。"""

import os
from pathlib import Path

import pytest
from playwright.sync_api import expect

from petforge_bridge.battle.run import begin


def capture(page, name):
    if os.environ.get("PETFORGE_CAPTURE") == "1":
        folder = Path(__file__).resolve().parents[4] / "logs" / "playtest"
        folder.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=folder / f"{name}.png")


def test_quote_then_credit_and_unassisted_transition(browser, site, web_game):
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    try:
        before = web_game.read()
        page.goto(site, wait_until="domcontentloaded")
        intro = page.locator("#opening")
        expect(intro).to_be_visible(timeout=1200)
        expect(intro).to_have_css("background-color", "rgb(0, 0, 0)")
        expect(page.locator("#game")).to_be_hidden()
        credit = page.locator("#opening cite")
        expect(credit).to_have_css("opacity", "0", timeout=800)
        expect(intro.locator("blockquote")).to_contain_text("一个名字")
        expect(intro.locator("blockquote")).to_have_css("opacity", "1", timeout=2500)
        expect(credit).to_have_css("opacity", "1", timeout=3000)
        expect(credit).to_contain_text("莎士比亚")
        expect(credit).to_contain_text("仲夏夜之梦")
        box = credit.bounding_box()
        assert box["x"] > 720 and box["y"] > 610
        assert intro.locator("button, img, svg, canvas, a").count() == 0
        capture(page, "00-opening")
        page.wait_for_function(
            """()=>{const el=document.querySelector('#opening .epigraph');
         if (!el)return false;
         const a=Number(getComputedStyle(el).opacity);return a>0&&a<0.65}""",
            timeout=6500,
        )
        expect(page.locator("#game")).to_be_hidden()
        expect(page.get_by_role("button", name="开始冒险")).to_be_visible(timeout=4000)
        assert web_game.read() == before
        page.reload(wait_until="networkidle")
        assert not intro.is_visible()
        expect(page.get_by_role("button", name="开始冒险")).to_be_visible(timeout=1500)
    finally:
        page.context.close()


@pytest.mark.parametrize("input_mode", ["click", "Space", "Enter", "Escape"])
def test_new_tab_can_skip_but_no_action_is_forwarded(browser, site, input_mode, web_game):
    page = browser.new_page(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
    try:
        page.goto(site, wait_until="domcontentloaded")
        intro = page.locator("#opening")
        expect(intro).to_be_visible(timeout=1200)
        expect(intro.locator("blockquote")).to_have_css("animation-name", "none")
        expect(intro.locator("cite")).to_be_visible()
        assert page.evaluate("document.documentElement.scrollWidth===innerWidth")
        if input_mode == "click":
            capture(page, "00-opening-mobile")
            intro.click(position={"x": 140, "y": 350})
        else:
            page.keyboard.press(input_mode)
        expect(page.get_by_role("button", name="开始冒险")).to_be_visible(timeout=2000)
        assert web_game.read().run.phase == "ready"
    finally:
        page.context.close()


def test_resume_does_not_battle_under_the_quote(browser, site, web_game):
    initial = web_game.apply(begin, seed=22)
    page = browser.new_page()
    try:
        page.goto(site, wait_until="networkidle")
        expect(page.locator("#opening")).to_be_visible(timeout=1000)
        page.wait_for_timeout(4900)
        assert web_game.read() == initial
        page.keyboard.press("Escape")
        expect(page.locator(".arena")).to_be_visible(timeout=2800)
        assert web_game.read() == initial
    finally:
        page.context.close()
