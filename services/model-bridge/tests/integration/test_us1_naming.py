from concurrent.futures import ThreadPoolExecutor

import pytest
from pydantic import ValidationError

from petforge_bridge.schema.models import Proposal
from petforge_bridge.schema.profile import Profile, Run


def camp(**kw):
    from petforge_bridge.service import Game

    game = Game()
    game.apply(lambda _: Profile(run=Run(**{"phase": "camp", "seeds": 6, "ore": 20, **kw})))
    return game


def raw(kind="guard", value=9, name="火焰护盾"):
    return Proposal(
        name=name,
        element="火",
        effects=[
            {"kind": kind, **value} if isinstance(value, dict) else {"kind": kind, "amount": value}
        ],
    )


def draft(game, token="t", candidate=None):
    from petforge_bridge.compiler.api import offer, request

    game.apply(request, "火焰护盾", "", source="manual", token=token)
    return game.apply(offer, token, candidate or raw()).run.draft


def test_preview_restore_cancel_stale_and_late():
    from petforge_bridge.compiler.api import cancel, confirm, offer
    from petforge_bridge.service import Game

    g = camp()
    d = draft(g)
    assert d.name == "火焰护盾" and not d.intent
    assert Game().read().run.draft == d
    assert not g.read().run.cards
    g.apply(cancel, d.token)
    for fun, args in [(confirm, ("t",)), (offer, ("t", raw()))]:
        with pytest.raises(ValueError, match="过期"):
            g.apply(fun, *args)
    assert g.read().run.seeds == 6 and g.read().run.ore == 20
    draft(g, "a")
    draft(g, "b")
    with pytest.raises(ValueError):
        g.apply(confirm, "a")


def test_confirmation_is_atomic_and_replay_is_free():
    from petforge_bridge.compiler.api import confirm

    g = camp(seeds=1)
    d = draft(g)
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(lambda _: g.apply(confirm, "t"), range(3)))
    state = g.read()
    assert len(state.run.cards) == len(state.library) == 1
    assert state.run.ore == 20 - d.quote.price and not state.run.seeds
    assert state.history[-1].card_id == state.library[0].card.uid
    assert g.apply(confirm, "t") == state
    with pytest.raises(ValueError, match="种子"):
        draft(g, "two")


@pytest.mark.parametrize("reason,option", [("铸料", {"ore": 0}), ("种子", {"seeds": 0})])
def test_resource_change_after_preview(reason, option):
    from petforge_bridge.compiler.api import confirm

    g = camp()
    draft(g)
    before = g.apply(lambda p: p.model_copy(update={"run": p.run.model_copy(update=option)}))
    with pytest.raises(ValueError, match=reason):
        g.apply(confirm, "t")
    assert g.read() == before


def test_full_does_not_eat_seed_and_incomplete_idea_cannot_enter():
    from petforge_bridge.compiler.api import confirm

    g = camp()
    d = draft(g, "x", raw("dream", {"percent": 150}))
    assert d.missing == ("dream",) and g.read().ideas
    with pytest.raises(ValueError, match="解锁"):
        g.apply(confirm, "x")
    for token in ("a", "b", "c"):
        draft(g, token)
        g.apply(confirm, token)
    before = g.read()
    with pytest.raises(ValueError, match="槽"):
        draft(g, "d")
    assert g.read().run.seeds == before.run.seeds


def test_boundaries_unsupported_text_and_client_override():
    from petforge_bridge.compiler.api import confirm, request

    g = camp()
    for invalid in ["", "  ", "a" * 25]:
        with pytest.raises(ValueError):
            g.apply(request, invalid, "", token="x", source="manual")
    with pytest.raises(ValueError):
        g.apply(request, "冲突", "永远先手 永远后手", token="bad", source="manual")
    with pytest.raises(ValidationError):
        Proposal.model_validate(dict(raw().model_dump(), price=-100))
    d = draft(g, candidate=raw("hit", 999))
    assert d.quote.notes and d.quote.rule.constraints
    assert g.apply(confirm, "t").run.cards[0].rule == d.quote.rule


def test_idempotency_key_with_different_payload_and_stale_revision():
    from petforge_bridge.compiler.api import request

    g = camp()
    args = {"source": "manual", "token": "order", "receipt": "operation"}
    state = g.apply(request, "炉火", "", **args)
    assert g.apply(request, "炉火", "", **args) == state
    with pytest.raises(ValueError, match="重复"):
        g.apply(request, "山火", "", **args)
    with pytest.raises(ValueError, match="过期"):
        g.apply(request, "炉火", "", token="b", source="manual", expected=0)
