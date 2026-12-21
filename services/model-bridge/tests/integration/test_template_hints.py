import pytest

from petforge_bridge.compiler.api import cancel
from petforge_bridge.compiler.routes import forge
from petforge_bridge.schema.profile import Profile, Run


@pytest.mark.parametrize(
    "title,intent,kind",
    [
        ("火焰护盾", "下次实际受伤时，反弹一半", "reflect"),
        ("火焰护盾", "只要护盾，不要反弹", "guard"),
        ("再睡五分钟", "", "sleep"),
        ("立刻醒来", "", "wake"),
        ("给自己回血", "", "heal"),
        ("宇宙终结者", "", "hit"),
    ],
)
def test_intent_outranks_name_in_local_recipe_advice(title, intent, kind):
    p = Profile(run=Run(phase="camp", ore=10, seeds=1))
    p = forge(p, token="u", source="template", name=title, intent=intent)
    assert p.run.draft.raw.effects[0].kind == kind
    assert p.run.draft.source == "template"
    if title == "宇宙终结者":
        assert p.run.draft.quote.rule.constraints


def test_explicit_invitation_is_not_rerolled_by_whitespace_or_unused_index():
    p = Profile(run=Run(phase="camp", ore=8, seeds=1))
    first = forge(p, token="one", source="template", invited=True, name="")
    after = cancel(first, "one")
    # 不允许给邀请偷偷附加一个手动配方，绕过复用。
    with pytest.raises(ValueError):
        forge(after, token="two", source="template", invited=True, name=" ", index=5)
    with pytest.raises(ValueError):
        forge(after, token="three", source="cloud", invited=True, name="", manual={"unused": 1})
    again = forge(after, token="four", source="template", invited=True, name="   ")
    assert first.run.draft.raw == again.run.draft.raw
