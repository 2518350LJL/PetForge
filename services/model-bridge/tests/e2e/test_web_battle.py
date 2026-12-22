import httpx
import pytest
from playwright.sync_api import expect


@pytest.mark.no_guide
def test_loopback_and_untrusted_writes(site):
    with httpx.Client(base_url=site, trust_env=False) as client:
        state = client.get("/api/state")
        assert state.status_code == 200
        assert client.get("/api/state", headers={"Host": "elsewhere.test"}).status_code == 403
        assert client.post("/api/act", json={"action": "start"}).status_code == 403
        assert (
            client.post(
                "/api/act",
                json={},
                headers={"Origin": "https://elsewhere.test", "X-Forge": state.json()["nonce"]},
            ).status_code
            == 403
        )
        assert client.get("/../data/player/profile.save").status_code == 404
        assert "frame-ancestors 'none'" in state.headers["content-security-policy"]


@pytest.mark.no_guide
def test_start_preview_cancel_play_pause(page, web_game):
    page.get_by_role("button", name="开始冒险").click()
    page.get_by_role("button", name="暂停", exact=True).click()
    b = web_game.read()
    assert page.locator("canvas").is_visible()
    for _ in range(2):
        page.locator('[data-card="pounce"]').click()
        expect(page.locator("#preview")).to_contain_text("12")
        page.get_by_role("button", name="取消预览").click()
    page.get_by_role("button", name="战报", exact=True).click()
    expect(page.locator("dialog")).to_contain_text("回合")
    page.keyboard.press("Escape")
    assert web_game.read() == b
    page.locator('[data-card="pounce"]').click()
    page.get_by_role("button", name="打出此牌").click()
    expect(page.locator("#enemy-hp")).to_contain_text("18")
    assert web_game.read().run.battle.pet.energy == b.run.battle.pet.energy - 2
    assert web_game.read().run.battle.step == 1
    page.get_by_role("button", name="继续", exact=True).click()
    expect(page.get_by_role("button", name="暂停", exact=True)).to_be_visible()
    page.locator("[data-action=speed]").click()
    expect(page.locator("[data-action=speed]")).to_contain_text("2")


@pytest.mark.no_guide
def test_responsive_ready_battle_and_hand(page):
    for w, h in [(1280, 720), (390, 844), (768, 1024)]:
        page.set_viewport_size({"width": w, "height": h})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.get_by_role("button", name="开始冒险").click()
    page.get_by_role("button", name="暂停", exact=True).click()
    for w, h in [(1366, 768), (390, 844), (820, 900)]:
        page.set_viewport_size({"width": w, "height": h})
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        expect(page.locator("[data-card]")).to_have_count(3)


@pytest.mark.no_guide
def test_untrusted_action_payloads_and_hidden_state(site, web_game):
    with httpx.Client(base_url=site, trust_env=False) as c:
        state = c.get("/api/state").json()
        headers = {"X-Forge": state["nonce"], "Origin": site}
        for action, body in (
            ("start", {"seed": 9}),
            ("template", {"index": 0, "price": 0}),
            ("act", {"uid": 1}),
            ("control", {"mode": "manual", "hp": 50}),
        ):
            reply = c.post(
                "/api/act",
                headers=headers,
                json={"action": action, "data": body, "key": "bad", "revision": 0},
            )
            assert reply.status_code == 400, reply.text
        assert web_game.read().revision == 0
        started = c.post(
            "/api/act", headers=headers, json={"action": "start", "key": "go", "revision": 0}
        ).json()
        assert not set(started["run"]) & {"route", "seed", "reports", "receipts"}
        assert not set(started["battle"]) & {"seed", "pattern"}
        assert "receipts" not in started
