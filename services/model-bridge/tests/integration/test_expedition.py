"""局种承诺同一环境与输入可复现，存档身份必须独立。"""

from itertools import pairwise

import pytest

from petforge_bridge.battle.run import begin, collect, step
from petforge_bridge.battle.turns import enemy_power
from petforge_bridge.compiler.routes import forge
from petforge_bridge.presenter import present
from petforge_bridge.schema.actions import validate_action
from petforge_bridge.schema.profile import Profile


def camp(profile):
    current = profile
    while not current.run.battle.winner:
        current = step(current)
    return collect(current)


def test_identical_invitation_is_tied_to_seed_not_save_uuid():
    first = camp(begin(Profile(), seed=22))
    names = set()
    for i in range(10):
        independent = first.model_copy(
            update={"run": first.run.model_copy(update={"uid": f"run{i}"})}
        )
        draft = forge(
            independent, token=f"order{i}", name="", source="template", invited=True
        ).run.draft
        names.add(draft.raw.model_dump_json())
    assert len(names) == 1


@pytest.mark.parametrize("code", ["0", "22", "  moon-8  ", "月光", "0003", "4294967295", "PF1-H-0"])
def test_share_reconstructs_an_independent_expedition(code):
    first = begin(Profile(), code=code, difficulty="normal")
    visible = present(first)
    assert "seed" not in visible["run"] and "route" not in visible["run"]
    share = visible["expedition"]["code"]
    restored = begin(Profile(), code=share)
    assert first.run.uid != restored.run.uid
    assert first.run.route == restored.run.route and first.run.seed == restored.run.seed
    assert first.run.difficulty == restored.run.difficulty
    assert first.run.battle == restored.run.battle
    left, right = camp(first), camp(restored)
    assert left.run.offers == right.run.offers
    assert begin(left).run.battle == begin(right).run.battle
    if code == "PF1-H-0":
        assert first.run.seed == 0 and first.run.difficulty == "hard"
    if code == "22":
        assert first.run.seed == 22


@pytest.mark.parametrize(
    "code",
    ["-1", "1e+12", "4294967296", "x" * 25, "PF2-H-42", "PF1-Q-z", "ABC 7", "<img>", "PF1-H-"],
)
def test_invalid_field_is_not_used(code):
    with pytest.raises(ValueError):
        begin(Profile(), code=code)


def test_no_camp_seed_replacement_and_no_breaking_old_saves():
    legacy = Profile.model_validate({"run": {"phase": "ready", "uid": "old", "seed": 22}})
    reference = begin(legacy)
    assert present(reference)["expedition"]["difficulty"] == "calm"
    chamber = camp(reference)
    assert begin(chamber).run.battle.foe.hp == 50
    for params in [{"code": "99"}, {"difficulty": "hard"}, {"seed": 0}]:
        with pytest.raises(ValueError):
            begin(chamber, **params)
    with pytest.raises(ValueError):
        validate_action("start", {"difficulty": "impossible"})


def test_start_contract_accepts_validated_seed_without_client_price():
    assert validate_action("start", {"code": "123", "difficulty": "hard"}) == {
        "code": "123",
        "difficulty": "hard",
    }
    with pytest.raises(ValueError):
        validate_action("start", {"seed": 22, "attack": 0})


def test_tutorial_fixed_challenge_afterwards_is_ordered():
    choices = ("calm", "normal", "hard", "nightmare")
    first = [begin(Profile(), code="22", difficulty=d) for d in choices]
    assert all(p.run.battle == first[0].run.battle for p in first)
    states = [begin(camp(p)).run.battle for p in first]
    assert all(a.foe.hp < b.foe.hp for a, b in pairwise(states))
    assert all(a.pet == b.pet for a, b in pairwise(states))
    assert all(enemy_power(a) <= enemy_power(b) for a, b in pairwise(states))
    assert enemy_power(states[-1].model_copy(update={"turn": 9})) > enemy_power(states[-1])


def test_restores_m5_paid_candidate_before_new_key():
    import hashlib
    import json

    from petforge_bridge.compiler.api import cancel, offer
    from petforge_bridge.schema.models import Proposal

    p = camp(begin(Profile(), 22))
    w = forge(p, token="queued", name="镜子", source="cloud")
    candidate = Proposal(name="镜子", element="金", effects=[{"kind": "reflect", "percent": 50}])
    preview = offer(w, "queued", candidate).run.draft.model_copy(update={"generation": 2})
    old = (p.run.uid, len(p.library), p.run.cleared, ("cloud", "镜子", "", False, None, None))
    key = hashlib.sha256(json.dumps(old, sort_keys=True).encode()).hexdigest()
    legacy = p.model_copy(update={"run": p.run.model_copy(update={"cache": {key: preview}})})
    opened = forge(legacy, token="restored", name="镜子", source="cloud")
    assert opened.run.draft.raw == candidate and opened.run.draft.generation == 2
    assert cancel(opened, "restored").run.ore == legacy.run.ore


def test_fast_foe_warning_includes_next_turn_fury():
    from petforge_bridge.battle.turns import advance
    from petforge_bridge.presenter import battle_view

    b = begin(camp(begin(Profile(), code="1", difficulty="normal"))).run.battle
    assert b.first == "foe"
    b = b.model_copy(update={"turn": 7})
    opportunity = advance(b)
    warning = battle_view(opportunity)
    actual = advance(advance(opportunity, "wait"))
    event = next(e for e in actual.events if e.turn == 8 and e.kind == "move")
    assert warning["incoming"] == event.amount and warning["fury"] > 0


def test_practice_keeps_default_level():
    assert validate_action("practice", {"code": "22"})["difficulty"] == "normal"
