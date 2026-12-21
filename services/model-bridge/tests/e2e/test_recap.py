import pytest
from playwright.sync_api import expect


@pytest.mark.parametrize("web_game", [22], indirect=True)
def test_first_report_is_read_only_and_replayable(page, web_game):
    page.get_by_role("button", name="开始冒险").click()
    page.get_by_role("button", name="暂停", exact=True).click()
    for _ in range(15):
        if page.locator("[data-action=collect]").count():
            break
        page.locator("[data-action=single]").click()
        page.wait_for_selector("main:not([inert])")
    page.get_by_role("button", name="前往营地").click()
    expect(page.locator("[data-action=recap]").first).to_be_visible()
    previous = web_game.read()
    page.locator("[data-action=recap]").first.click()
    page.locator(".loglist button").last.click()
    expect(page.locator(".proof")).to_contain_text("规则 v1")
    page.get_by_role("button", name="回放过程").click()
    expect(page.locator("#playback")).to_contain_text("回合")
    page.keyboard.press("Escape")
    assert web_game.read() == previous
