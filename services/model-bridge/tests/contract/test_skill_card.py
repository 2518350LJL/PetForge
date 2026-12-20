from copy import deepcopy

import pytest
from jsonschema import Draft202012Validator
from pydantic import ValidationError


def sample():
    return {
        "uid": "card1",
        "version": 1,
        "source": "manual",
        "rule": {
            "name": "山枕",
            "element": "土",
            "energy": 2,
            "scope": "battle",
            "effects": [{"kind": "attack", "amount": 3}, {"kind": "guard", "amount": 5}],
            "constraints": [{"kind": "uses", "count": 2}],
        },
    }


def test_item_variants_not_array_oneof():
    from petforge_bridge.schema.models import Card

    valid = sample()
    old = {"type": "array", "oneOf": [{"required": [k]} for k in ("stat", "type", "targeting")]}
    assert [
        e.validator for e in Draft202012Validator(old).iter_errors(valid["rule"]["effects"])
    ] == ["oneOf"]
    schema = Card.model_json_schema()
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema).validate(valid)
    assert Card.model_validate(valid).model_dump(mode="json") == valid


@pytest.mark.parametrize(
    "key,value",
    [
        ("effects", []),
        ("effects", [{}]),
        ("effects", [{"kind": "hit"}]),
        ("effects", [{"kind": "reflect", "amount": 12}]),
        ("effects", [{"kind": "guard", "amount": True}]),
        ("effects", [{"kind": "guard", "amount": -1}]),
        ("effects", [{"kind": "sleep", "turns": 4}]),
        ("effects", [{"kind": "eval", "script": "bad"}]),
        ("effects", [{"kind": "wake", "extra": 2}]),
        ("effects", [{"kind": "heal", "amount": 999}]),
        ("constraints", [{}]),
        ("constraints", [{"kind": "uses", "count": 0}]),
        ("constraints", [{"kind": "uses", "percent": 30}]),
        ("constraints", [{"kind": "when", "condition": "not_real"}]),
        ("energy", "1"),
        ("element", "光"),
        ("scope", "forever"),
    ],
)
def test_bad_variants_rejected_by_schema_and_at_runtime(key, value):
    from petforge_bridge.schema.models import Card

    bad = deepcopy(sample())
    bad["rule"][key] = value
    assert not Draft202012Validator(Card.model_json_schema()).is_valid(bad)
    with pytest.raises(ValidationError):
        Card.model_validate(bad)


def test_raw_is_not_card_and_has_no_authority():
    from petforge_bridge.schema.models import Card, Proposal

    raw = sample()["rule"]
    raw["effects"][0]["amount"] = 999
    assert Proposal.model_validate(raw).effects[0].amount == 999
    with pytest.raises(ValidationError):
        Proposal.model_validate(dict(raw, confirmed=True))
    with pytest.raises(ValidationError):
        Card.model_validate(raw)
    with pytest.raises(ValidationError):
        Card.model_validate(dict(sample(), version=2))
    with pytest.raises(ValidationError):
        Card.model_validate(dict(sample(), source="untrusted"))


@pytest.mark.parametrize("version", [True, 1.0, "1", 0, 2])
def test_version_must_be_exact_int(version):
    from petforge_bridge.schema.models import Card

    with pytest.raises(ValidationError):
        Card.model_validate({**sample(), "version": version})
