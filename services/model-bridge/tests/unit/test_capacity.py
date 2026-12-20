import pytest


@pytest.mark.parametrize(
    "free,carried,used", [(0, 1, 1), (0, 3, 3), (1, 3, 2), (2, 3, 1), (3, 3, 0), (1, 0, 0)]
)
def test_signature_exemptions(free, carried, used):
    from petforge_bridge.collection.capacity import occupied

    assert occupied(temporary=0, carried=carried, free=free) == used
    assert occupied(temporary=2, carried=carried, free=free) == used + 2


def test_growth_caps_and_release():
    from petforge_bridge.collection.capacity import capacity, require_room

    assert [capacity(n) for n in (0, 1, 3, 8, 18)] == [3, 4, 6, 9, 9]
    with pytest.raises(ValueError, match="槽"):
        require_room(3, 3)
    require_room(3, 2)
    require_room(4, 3)
