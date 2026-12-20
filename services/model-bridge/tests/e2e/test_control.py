from playwright.sync_api import expect


def test_control_editor_and_handover(page, web_game):
    page.get_by_role("button", name="开始冒险").click()
    page.get_by_role("button", name="暂停", exact=True).click()
    page.get_by_role("button", name="出牌设置").click()
    page.locator("#mode").select_option("allow")
    page.locator('[data-permit="pounce"]').check()
    page.locator('[data-lock="wall"]').check()
    page.locator("#reserve").fill("3")
    page.get_by_role("button", name="保存设置").click()
    expect(page.locator("dialog")).not_to_be_visible()
    b = web_game.read().run.battle
    assert b.control.mode == "allow" and b.control.reserve == 3
    assert b.control.locked == ("wall",) and b.control.allowed == ("pounce",)
    for _ in range(2):
        page.get_by_role("button", name="接管", exact=True).click()
        page.get_by_role("button", name="交还", exact=True).click()
        expect(page.get_by_role("button", name="接管", exact=True)).to_be_visible()
    state = web_game.read().run.battle
    assert state.control == b.control and state.step == 0
