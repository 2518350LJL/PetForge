from petforge_bridge.schema.profile import Profile, Run
from petforge_bridge.service import Game
from petforge_bridge.web import Command, perform


def test_receipt_after_process_restart_cannot_dispatch_a_second_cloud_job():
    game = Game()
    p = game.apply(lambda _: Profile(run=Run(phase="camp", seeds=1, ore=5)))
    cmd = Command(
        action="forge", key="original", revision=p.revision, data={"name": "雨", "source": "cloud"}
    )
    created, fresh = perform(game, cmd)
    assert fresh and created["run"]["wish"]["token"] == "original"
    replay, fresh = perform(Game(), cmd)
    assert not fresh and replay == created
