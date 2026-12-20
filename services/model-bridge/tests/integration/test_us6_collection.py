from petforge_bridge.compiler.api import confirm
from petforge_bridge.compiler.routes import forge
from petforge_bridge.schema.models import Proposal
from petforge_bridge.schema.profile import Profile, Run


def test_a_clamp_alone_never_awards_rarity():
    p = Profile(run=Run(phase="camp", seeds=2, ore=12))
    raw = Proposal(name="纸壳", element="土", effects=[{"kind": "guard", "amount": 0}])
    p = confirm(forge(p, name="纸壳", token="a", source="manual", manual=raw), "a")
    assert not p.achievements and p.history[-1].notes
    p = confirm(forge(p, name="流星", token="b", source="template", index=7), "b")
    assert "rare" in p.achievements and p.bonus_slots == 1
