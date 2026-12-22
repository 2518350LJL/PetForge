import pytest
from playwright.sync_api import expect


def press(page, label):
    page.get_by_role("button",name=label,exact=True).click()
    page.wait_for_selector("main:not([inert])")


def play(page,uid):
    page.locator(f'[data-card="{uid}"]').click()
    press(page,"打出此牌")


def test_trainer_waits_for_real_action_and_teaches_the_whole_loop(page,web_game):
    press(page,"开始冒险")
    expect(page.locator("#coach")).to_contain_text("飞扑")
    expect(page.locator("[data-action=control]")).not_to_be_visible()
    page.wait_for_timeout(6100)
    assert web_game.read().run.battle.step==0
    page.locator('[data-card=pounce]').click()
    press(page,"取消预览")
    assert web_game.read().run.battle.pet.energy==4
    play(page,"pounce")
    expect(page.locator("#coach")).to_contain_text("铁壁",timeout=5500)
    assert web_game.read().run.battle.step==2
    play(page,"wall")
    expect(page.locator("#coach")).to_contain_text("自动",timeout=6000)
    assert web_game.read().run.battle.pet.guard==5
    press(page,"交给瞌睡猫")
    page.locator('[data-action="speed"]').click()
    page.locator('[data-action="speed"]').click()
    expect(page.locator("[data-action=collect]")).to_be_visible(timeout=13500)
    press(page,"前往营地")
    expect(page.locator("#coach")).to_contain_text("遗物")
    page.locator("[data-loot]").first.click()
    expect(page.locator("#coach")).to_contain_text("招名")
    page.locator("#forge-name").fill("喵拳")
    press(page,"生成预览")
    press(page,"确认铸造")
    expect(page.locator("#coach")).to_contain_text("下一战")
    uid=web_game.read().run.pinned
    press(page,"下一战")
    expect(page.locator("#coach")).to_contain_text("喵拳",timeout=6200)
    play(page,uid)
    assert web_game.read().run.battle.used[uid]==1
    expect(page.locator("#coach")).not_to_be_visible()


def test_setup_and_separate_sandbox_never_change_main_profile(page,web_game):
    press(page,"难度与种子")
    page.locator("#route-code").fill("PF1-H-22")
    press(page,"保存设置")
    press(page,"开始冒险")
    press(page,"跳过引导")
    press(page,"暂停")
    p=web_game.read()
    assert p.run.seed==22 and p.run.difficulty=="hard"
    press(page,"冒险菜单")
    expect(page.locator("dialog")).to_contain_text("PF1-H-22")
    press(page,"新手演练")
    expect(page.locator("#coach")).to_contain_text("飞扑")
    assert web_game.read()==p
    play(page,"pounce")
    press(page,"退出演练")
    expect(page.locator("[data-action=pause]")).to_have_text("继续")
    assert web_game.read()==p


def test_title_rules_and_mobile(page):
    page.set_viewport_size({"width":390,"height":844})
    press(page,"难度与种子")
    expect(page.locator("[data-difficulty]")).to_have_count(4)
    page.locator("#route-code").fill("PF2-H-not-a-valid-seed")
    press(page,"保存设置")
    expect(page.locator(".inline-error")).to_be_visible()
    page.locator("#route-code").fill("MIAO-42")
    page.locator("[data-difficulty=nightmare]").click()
    press(page,"保存设置")
    press(page,"开始冒险")
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    expect(page.locator("#coach")).to_contain_text("飞扑")
    press(page,"跳过引导")
    press(page,"冒险菜单")
    expect(page.locator("#challenge-code")).to_have_value("PF1-N-MIAO-42")


@pytest.mark.parametrize("web_game",[22],indirect=True)
def test_one_rule_rewrite_can_be_previewed_and_traced(page,web_game):
    press(page,"开始冒险")
    press(page,"跳过引导")
    press(page,"暂停")
    for i in range(3):
        play(page,"pounce")
        if i!=2:
            press(page,"下一步")
    press(page,"前往营地")
    page.locator("[data-loot=bell]").click()
    expect(page.locator("[data-loot]")).to_have_count(0)
    p=web_game.read()
    press(page,"规则实验")
    press(page,"苏醒")
    expect(page.locator("#lab-result")).to_contain_text("8")
    assert web_game.read()==p
    press(page,"激活规则")
    assert web_game.read().run.ore==p.run.ore-3
    press(page,"下一战")
    press(page,"暂停")
    play(page,"nap")
    press(page,"下一步")
    expect(page.locator(".chain")).to_contain_text("惊醒")
    assert any(e.uid=="trial_rule" and e.amount==8 for e in web_game.read().run.battle.events)
