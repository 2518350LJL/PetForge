import json
import threading

import httpx
import pytest

from petforge_bridge.schema.profile import Wish


def wish():
    return Wish(token="one", run_id="first", source="cloud", name="岩盾", intent="给我盾")


def response(usage=True):
    obj = {
        "choices": [
            {
                "message": {
                    "content": json.dumps(
                        {
                            "name": "岩盾",
                            "element": "土",
                            "effects": [{"kind": "guard", "amount": 6}],
                        }
                    )
                }
            }
        ]
    }
    if usage:
        obj["usage"] = {"total_tokens": 34}
    return httpx.Response(200, json=obj)


def enable(client, n=1):
    client.configure("https://provider.example/v1", "test-chat", "test-secret", n, consent=True)


def test_no_opt_in_no_network_and_every_send_has_a_limit():
    from petforge_bridge.llm.cloud import Cloud, ModelUnavailable

    calls = []

    def fake(req):
        calls.append(req)
        assert req.url.path == "/v1/chat/completions"
        assert req.headers["Authorization"] == "Bearer test-secret"
        body = json.loads(req.content)
        assert body["response_format"] == {"type": "json_object"}
        assert not any(k in req.content for k in (b"library", b"receipts", b"test-secret"))
        return response()

    client = Cloud(transport=httpx.MockTransport(fake))
    with pytest.raises(ModelUnavailable):
        client.generate(wish(), ["guard"])
    assert not calls
    with pytest.raises(ValueError):
        client.configure("https://example.org", "test", "key", 2, consent=False)
    enable(client)
    assert client.generate(wish(), ["guard"]).effects[0].amount == 6
    assert client.summary()["tokens"] == 34 and "test-secret" not in str(client.summary())
    with pytest.raises(ModelUnavailable):
        client.generate(wish(), ["guard"])
    client.off()
    with pytest.raises(ModelUnavailable):
        client.generate(wish(), ["guard"])
    assert len(calls) == 1


def test_unknown_usage_timeout_malformed_and_no_automatic_retry():
    from petforge_bridge.llm.cloud import Cloud, ModelUnavailable

    attempts = []

    def fake(req):
        attempts.append(1)
        if len(attempts) == 1:
            raise httpx.ReadTimeout("failure")
        if len(attempts) == 2:
            return httpx.Response(200, json={"no": "answer"})
        return response(False)

    c = Cloud(transport=httpx.MockTransport(fake))
    enable(c, 3)
    for _ in range(2):
        with pytest.raises(ModelUnavailable):
            c.generate(wish(), ["guard"])
    assert len(attempts) == 2
    c.generate(wish(), ["guard"])
    assert c.summary()["unknown"] == 3 and c.summary()["tokens"] == 0
    with pytest.raises(ModelUnavailable):
        c.generate(wish(), ["guard"])
    assert len(attempts) == 3


def test_cancellation_cannot_unspend_a_provider_call():
    from petforge_bridge.compiler.api import cancel
    from petforge_bridge.compiler.routes import complete_cloud, forge
    from petforge_bridge.llm.cloud import Cloud
    from petforge_bridge.schema.profile import Profile, Run
    from petforge_bridge.service import Game

    called = threading.Event()
    release = threading.Event()

    def fake(req):
        called.set()
        assert release.wait(5)
        return response()

    c = Cloud(transport=httpx.MockTransport(fake))
    enable(c)
    g = Game()
    g.apply(lambda p: Profile(run=Run(phase="camp", ore=5, seeds=1)))
    g.apply(forge, token="one", source="cloud", name="岩盾")
    worker = threading.Thread(target=complete_cloud, args=(g, c, "one"))
    worker.start()
    try:
        assert called.wait(5)
        before = g.apply(cancel, "one")
    finally:
        release.set()
        worker.join(5)
    assert not worker.is_alive() and g.read() == before and not before.run.cards
    assert c.summary()["tokens"] == 34
    assert "test-secret" not in str(g.read().model_dump())


@pytest.mark.parametrize(
    "url",
    [
        "http://example.org",
        "https://user:pass@example.org/v1",
        "https://127.0.0.1/a",
        "https://example.org?a=b",
        "https://localhost/test",
    ],
)
def test_provider_endpoint_is_restricted(url):
    from petforge_bridge.llm.cloud import Cloud

    with pytest.raises(ValueError):
        Cloud().configure(url, "model", "key", 1, consent=True)
