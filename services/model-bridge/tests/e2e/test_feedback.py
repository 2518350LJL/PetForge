from playwright.sync_api import expect


def test_event_timeline_updates_hp_and_shows_number(page, web_game):
    page.get_by_role("button", name="开始冒险").click()
    page.get_by_role("button", name="跳过引导").click()
    page.get_by_role("button", name="暂停", exact=True).click()
    page.evaluate(
        """() => {
          window.__fx = {hp: [], pops: []};
          const obs = new MutationObserver(() => {
            const hp = document.querySelector('#enemy-hp')?.textContent.trim();
            if (hp && window.__fx.hp.at(-1) !== hp) window.__fx.hp.push(hp);
            const pops = [...document.querySelectorAll('.damage-pop')].map(x => x.textContent.trim());
            if (pops.length && window.__fx.pops.at(-1) !== pops.join(',')) window.__fx.pops.push(pops.join(','));
          });
          obs.observe(document.querySelector('#game'), {subtree: true, childList: true, characterData: true});
        }"""
    )
    page.locator('[data-card="pounce"]').click()
    page.get_by_role("button", name="打出此牌").click()
    page.wait_for_selector("main:not([inert])")
    fx = page.evaluate("window.__fx")
    assert any(text.startswith("18") for text in fx["hp"]), fx["hp"]
    assert any("−12" in text for text in fx["pops"]), fx["pops"]
    assert web_game.read().run.battle.foe.hp == 18
    expect(page.locator("#enemy-hp")).to_contain_text("18")


def test_muted_and_reduced_motion_still_play(page, web_game):
    page.emulate_media(reduced_motion="reduce")
    page.get_by_role("button", name="开始冒险").click()
    page.get_by_role("button", name="跳过引导").click()
    page.get_by_role("button", name="暂停", exact=True).click()
    page.get_by_role("button", name="关闭音效").click()
    expect(page.get_by_role("button", name="开启音效")).to_be_visible()
    page.locator('[data-card="pounce"]').click()
    page.get_by_role("button", name="打出此牌").click()
    page.wait_for_selector("main:not([inert])")
    assert web_game.read().run.battle.foe.hp == 18


def test_replay_can_pause_resume_and_exit_without_touching_save(page, web_game):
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
    page.get_by_role("button", name="回放过程").click()
    expect(page.locator("#playback")).to_contain_text("回合")
    page.get_by_role("button", name="暂停回放").click()
    expect(page.get_by_role("button", name="继续回放")).to_be_visible()
    frozen = page.locator("#playback").inner_text()
    page.wait_for_timeout(900)
    assert page.locator("#playback").inner_text() == frozen
    page.get_by_role("button", name="继续回放").click()
    expect(page.locator("#playback")).to_contain_text("2 /", timeout=3000)
    page.keyboard.press("Escape")
    expect(page.locator("dialog")).not_to_be_visible()
    assert web_game.read() == previous
