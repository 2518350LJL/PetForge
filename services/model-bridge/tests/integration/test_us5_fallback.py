import pytest

from petforge_bridge.compiler.api import cancel, confirm, request
from petforge_bridge.schema.profile import Profile, Run
from petforge_bridge.service import Game


@pytest.mark.parametrize("status", ["no_key", "offline", "timeout", "invalid"])
def test_offline_never_consumes_before_confirm_and_tracks_source(status):
    from petforge_bridge.collection.history import history
    from petforge_bridge.compiler.fallback import choose, templates

    choices = templates()
    assert len(choices) >= 3
    for index, template in enumerate(choices):
        game = Game()
        game.apply(lambda p: Profile(run=Run(phase="camp", seeds=1, ore=12)))
        game.apply(request, "绝地猫爪", "", source="external", token="lost")
        game.apply(cancel, "lost", status)
        p = game.apply(choose, index, "绝地猫爪", token="offline")
        assert p.run.draft.source == "template" and p.run.seeds == 1
        q = p.run.draft.quote
        assert p.run.draft.raw == template
        if template.effects[0].kind == "hit" and template.effects[0].amount == 40:
            assert q.notes and q.rule.effects[0].amount == 30 and q.rule.constraints[0].count == 1
        else:
            assert [e.model_dump() for e in q.rule.effects] == [
                e.model_dump() for e in template.effects
            ]
        game.apply(confirm, "offline")
        list_ = history(Game().read())
        assert list_[0].source == "template" and list_[0].status == "confirmed"
        assert any(h.status == status for h in list_)
        assert not Game().read().run.seeds
