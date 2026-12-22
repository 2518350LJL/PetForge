import pytest
from playwright.sync_api import expect


def click(page, label):
    page.get_by_role("button", name=label, exact=True).click()
    page.wait_for_selector("main:not([inert])")


def first_camp(page):
    click(page, "开始冒险")
    click(page, "暂停")
    for i in range(3):
        page.locator('[data-card="pounce"]').click()
        click(page, "打出此牌")
        if i < 2:
            click(page, "下一步")
    click(page, "前往营地")


def craft(page, name, index):
    page.locator("#forge-name").fill(name)
    page.locator("#recipe").select_option(str(index))
    click(page, "生成预览")
    click(page, "确认铸造")
    expect(page.locator("#forge-name")).to_be_visible()


@pytest.mark.parametrize("web_game", [2], indirect=True)
@pytest.mark.no_guide
def test_recoverable_chaos_and_undo(page, web_game):
    first_camp(page)
    page.locator("[data-loot]").first.click()
    expect(page.locator("[data-loot]")).to_have_count(0)
    assert web_game.read().run.relics
    craft(page, "月牙爪", 0)
    craft(page, "小被子", 2)
    before = web_game.read()
    click(page, "进化与融合")
    page.locator("#process").select_option("chaos")
    click(page, "查看方案")
    expect(page.locator("#risk")).to_contain_text("未知")
    page.reload(wait_until="networkidle")
    click(page, "接受风险并融合")
    expect(page.locator("#outcome")).to_contain_text("失败品")
    after = web_game.read()
    assert after.library[-1].failed
    evidence(page, "13-failed", web_game)
    assert after.run.ore == before.run.ore - 2
    click(page, "使用时光沙漏")
    click(page, "消耗 1 个沙漏")
    expect(page.locator("dialog")).not_to_be_visible()
    restored = web_game.read()
    assert restored.run.cards == before.run.cards and restored.run.hourglasses == 0
    assert restored.run.ore == after.run.ore and restored.library[-1].lost_in == restored.run.uid
    click(page, "图鉴")
    expect(page.locator("dialog")).to_contain_text("遗失配方")
    evidence(page, "14-lost", web_game)


@pytest.mark.parametrize("web_game", [22], indirect=True)
@pytest.mark.no_guide
def test_free_teaching_manual_creation_and_preview_persistence(page, web_game):
    first_camp(page)
    page.locator("[data-loot=pillow]").click()
    expect(page.locator("[data-loot]")).to_have_count(0)
    assert web_game.read().run.relics == ("pillow",)
    click(page, "手动拼装")
    page.locator("#forge-name").fill("纸壳小剑")
    page.locator('[data-kind="0"]').select_option("hit")
    page.locator('[data-value="0"]').fill("22")
    click(page, "生成预览")
    d = web_game.read().run.draft
    assert d.source == "manual"
    page.reload(wait_until="networkidle")
    expect(page.locator("#proposal")).to_contain_text("纸壳小剑")
    assert web_game.read().run.draft == d
    click(page, "确认铸造")
    expect(page.locator("#forge-name")).to_be_visible()
    paid = web_game.read().run.ore
    click(page, "教导")
    page.locator("#phrase").fill("等岩蟹预告重击才赖床")
    click(page, "预览教导")
    expect(page.locator("#lesson-preview")).to_contain_text("赖床")
    click(page, "保存教导")
    expect(page.locator("#active-lesson")).to_contain_text("赖床")
    assert web_game.read().run.ore == paid
    click(page, "下一战")
    click(page, "暂停")
    click(page, "下一步")
    expect(page.locator("#enemy-hp")).not_to_contain_text("50 / 50")
    click(page, "下一步")
    click(page, "下一步")
    assert any(e.kind == "teach" and "重击" in e.text for e in web_game.read().run.battle.events)


def evidence(page, name, web_game):
    import json
    import os
    from pathlib import Path

    if os.environ.get("PETFORGE_CAPTURE") == "1":
        path = Path(__file__).resolve().parents[4] / "logs" / "playtest"
        path.mkdir(parents=True, exist_ok=True)
        page.wait_for_timeout(730 if name.endswith(("title", "restart")) else 360)
        page.screenshot(path=path / f"{name}.png", full_page=True)
        p = web_game.read()
        payload = {
            "phase": p.run.phase,
            "stars": p.run.stars,
            "carry": p.carry,
            "earned": p.achievements,
            "ore": p.run.ore,
            "seeds": p.run.seeds,
            "signatures": p.signatures,
            "cards": [c.model_dump(mode="json") for c in p.run.cards],
            "battle": p.run.battle.model_dump(mode="json") if p.run.battle else None,
        }
        (path / f"{name}.json").write_text(
            json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf8"
        )


def choose_relic(page, index=1):
    page.locator("[data-loot]").nth(index).click()
    expect(page.locator("[data-loot]")).to_have_count(0)


def lesson(page, text):
    click(page, "教导")
    page.locator("#phrase").fill(text)
    click(page, "预览教导")
    expect(page.locator("#lesson-preview")).to_contain_text("赖床")
    click(page, "保存教导")
    expect(page.locator("#active-lesson")).to_contain_text("赖床")


def finish(page, game, *, lose=False):
    for _ in range(68):
        b = game.read().run.battle
        if b.winner:
            return b
        click(page, "留手" if lose and b.actor == "pet" else "下一步")
    pytest.fail("实际 Web 对局没有结束")


@pytest.mark.parametrize("web_game", [22], indirect=True)
@pytest.mark.no_guide
def test_four_battles_collect_restart_and_teach_again(page, web_game):
    evidence(page, "01-title", web_game)
    first_camp(page)
    evidence(page, "02-camp", web_game)
    choose_relic(page)
    page.locator("#forge-name").fill("银河落爪")
    page.locator("#recipe").select_option("7")
    page.locator("#forge-element").select_option("水")
    click(page, "生成预览")
    expect(page.locator("#proposal")).to_contain_text("30")
    evidence(page, "03-forge", web_game)
    click(page, "确认铸造")
    uid = web_game.read().run.pinned
    click(page, "图鉴")
    click(page, "绑定本命")
    expect(page.locator("dialog")).to_contain_text("取消本命")
    page.keyboard.press("Escape")
    lesson(page, "等敌人重击才赖床")
    evidence(page, "04-lesson", web_game)
    for index in (2, 3, 4):
        if index > 2:
            choose_relic(page)
        if index == 4:
            lesson(page, "开场就赖床；对手重击时用赖床")
        click(page, "下一战")
        click(page, "暂停")
        if index == 2:
            page.locator(f'[data-card="{uid}"]').click()
            expect(page.locator("#preview")).to_contain_text("24")
            evidence(page, "05-preview", web_game)
            click(page, "打出此牌")
            assert web_game.read().run.battle.foe.hp == 33
        if index == 4:
            evidence(page, "07-boss", web_game)
        b = finish(page, web_game)
        assert b.winner == "pet"
        if index == 4:
            assert any(e.kind == "teach" and "开场" in e.text for e in b.events)
            evidence(page, "08-win", web_game)
        click(page, "查看结算" if index == 4 else "前往营地")
        if index == 2:
            click(page, "追溯")
            evidence(page, "06-discovery", web_game)
            click(page, "收藏奇效")
            expect(page.locator("dialog")).to_contain_text("已收藏")
            page.keyboard.press("Escape")
    result = web_game.read()
    assert result.run.phase == "end" and len(result.run.reports) == 4
    assert result.favorites and result.signatures == (uid,)
    assert result.run.settled and not result.run.cards
    evidence(page, "09-settlement", web_game)
    page.reload(wait_until="networkidle")
    assert web_game.read() == result
    click(page, "再来一局")
    evidence(page, "10-restart", web_game)
    assert web_game.read().run.ore == result.carry
    click(page, "开始冒险")
    click(page, "暂停")
    fresh = web_game.read()
    assert fresh.run.carried == (uid,) and fresh.run.uid != result.run.uid
    assert fresh.run.battle.lesson.uid == result.active_lesson
    assert not fresh.run.relics and not fresh.run.seeds


@pytest.mark.parametrize("web_game", [22], indirect=True)
@pytest.mark.no_guide
def test_early_defeat_keeps_recipe_and_old_lesson(page, web_game):
    first_camp(page)
    choose_relic(page, 0)
    craft(page, "旧梦", 0)
    uid = web_game.read().run.pinned
    lesson(page, "开场用旧梦；等对手重击才赖床")
    click(page, "下一战")
    click(page, "暂停")
    assert finish(page, web_game, lose=True).winner == "foe"
    click(page, "查看结算")
    p = web_game.read()
    assert p.run.cleared == 1 and p.run.settled
    evidence(page, "11-loss", web_game)
    click(page, "再来一局")
    click(page, "开始冒险")
    click(page, "暂停")
    click(page, "下一步")
    assert any("缺少" in e.text for e in web_game.read().run.battle.events)
    assert finish(page, web_game).winner == "pet"
    click(page, "前往营地")
    choose_relic(page)
    click(page, "图鉴")
    click(page, "复刻 · 3 铸料")
    expect(page.locator("dialog")).not_to_be_visible()
    now = web_game.read()
    copied = now.run.cards[-1]
    assert copied.uid != uid and copied.rule == p.library[0].card.rule
    click(page, "下一战")
    click(page, "暂停")
    # 重开换种，第二战可能由速度更高的敌人先手。
    if web_game.read().run.battle.actor == "foe":
        click(page, "下一步")
        assert not web_game.read().run.battle.used
    ready = web_game.read().run.battle
    assert ready.turn == 1 and ready.actor == "pet"
    click(page, "下一步")
    acted = web_game.read().run.battle
    assert any(e.kind == "teach" and e.uid == p.active_lesson for e in acted.events)
    assert any(e.kind == "cast" and e.uid == copied.uid for e in acted.events)
    evidence(page, "12-reuse", web_game)


@pytest.mark.parametrize("web_game", [22], indirect=True)
@pytest.mark.no_guide
def test_evolve_trigger_trace_and_first_lock(page, web_game):
    first_camp(page)
    choose_relic(page, 0)
    click(page, "手动拼装")
    page.locator("#forge-name").fill("一觉到天亮")
    click(page, "预存蓄梦")
    expect(page.locator("#proposal")).to_contain_text("还差")
    expect(page.get_by_role("button", name="确认铸造")).to_be_disabled()
    evidence(page, "15-idea", web_game)
    click(page, "放弃")
    click(page, "灵感模板")
    craft(page, "竹壳", 2)
    click(page, "进化与融合")
    click(page, "查看方案")
    evidence(page, "16-evolve", web_game)
    page.get_by_role("button", name="进化为此版本").nth(1).click()
    expect(page.locator("#outcome")).to_contain_text("破盾")
    click(page, "下一战")
    click(page, "暂停")
    for _ in range(4):
        click(page, "下一步")
    b = web_game.read().run.battle
    assert any(e.kind == "break_back" for e in b.events)
    expect(page.locator(".chain")).to_contain_text("破盾")
    evidence(page, "17-chain", web_game)
    page.locator(".chain").click()
    expect(page.locator(".proof")).to_contain_text("破盾")
    page.keyboard.press("Escape")
    assert finish(page, web_game).winner == "pet"
    click(page, "前往营地")
    choose_relic(page)
    assert "inventor" in web_game.read().achievements
    click(page, "图鉴")
    click(page, "创意与历史")
    click(page, "重新铸造")
    click(page, "生成预览")
    click(page, "确认铸造")
    current = web_game.read()
    assert current.run.cards[-1].rule.effects[0].kind == "dream"
    click(page, "下一战")
    click(page, "暂停")
    click(page, "下一步")
    expect(page.locator(".live-rules")).to_contain_text("蓄梦")
    evidence(page, "18-unlocked", web_game)


@pytest.mark.parametrize("web_game", [2], indirect=True)
@pytest.mark.no_guide
def test_clock_with_failed_piece_survives_as_a_build(page, web_game):
    first_camp(page)
    page.locator("[data-loot=clock]").click()
    expect(page.locator("[data-loot]")).to_have_count(0)
    craft(page, "月牙爪", 0)
    craft(page, "小被子", 2)
    click(page, "进化与融合")
    page.locator("#process").select_option("chaos")
    click(page, "查看方案")
    click(page, "接受风险并融合")
    click(page, "下一战")
    click(page, "暂停")
    click(page, "下一步")
    click(page, "下一步")
    page.locator("[data-card=nap]").click()
    click(page, "打出此牌")
    current = web_game.read()
    assert current.run.battle.events[-1].kind == "wake_guard"
    assert current.run.battle.events[-1].uid == current.run.pinned
    assert current.run.battle.pet.guard == 10
    evidence(page, "19-clock", web_game)
