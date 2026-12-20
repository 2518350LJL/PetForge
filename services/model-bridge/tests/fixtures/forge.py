from petforge_bridge.compiler.api import confirm
from petforge_bridge.compiler.routes import forge
from petforge_bridge.schema.profile import Profile, Run


def pair(seed=9):
    p = Profile(
        run=Run(
            phase="camp",
            uid="demo",
            seed=seed,
            cleared=1,
            route=("bud", "crab", "frog", "fox"),
            seeds=6,
            ore=32,
            hourglasses=1,
        )
    )
    for n, (index, name) in enumerate([(2, "纸盾"), (0, "小爪")]):
        p = confirm(
            forge(p, name=name, index=index, source="template", token="p" + str(n)), "p" + str(n)
        )
    return p


def ids(p):
    return tuple(c.uid for c in p.run.cards)
