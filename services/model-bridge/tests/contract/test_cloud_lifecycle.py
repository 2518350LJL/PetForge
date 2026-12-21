"""云端授权的边界。仅用本地模拟适配器，不连接任何服务商。"""

import json

import httpx
import pytest

from petforge_bridge.llm.cloud import Cloud, ModelUnavailable
from petforge_bridge.schema.profile import Wish


def sample():
    return Wish(token="probe", run_id="trial", name="盾", intent="", source="cloud")


def reply(name="盾"):
    raw = json.dumps({"name": name, "element": "水", "effects": [{"kind": "guard", "amount": 6}]})
    raw = raw.replace("example-value", r"example\u002dvalue")
    return httpx.Response(
        200, json={"usage": {"total_tokens": 12}, "choices": [{"message": {"content": raw}}]}
    )


def allow(c):
    c.configure("https://provider.example/v1", "chat", "example-value", 3, consent=True)


def test_do_not_accept_escaped_credentials():
    provider = Cloud(transport=httpx.MockTransport(lambda r: reply("example-value")))
    allow(provider)
    with pytest.raises(ModelUnavailable):
        provider.generate(sample(), ["guard"])


def test_no_automatic_retry_under_new_consent():
    calls = []

    def fake(req):
        calls.append(req.url.path)
        return reply()

    provider = Cloud(transport=httpx.MockTransport(fake))
    allow(provider)
    ticket = provider.generation()
    provider.off()
    allow(provider)
    with pytest.raises(ModelUnavailable):
        provider.generate(sample(), ["guard"], ticket=ticket)
    assert not calls and provider.summary()["calls"] == 0


def test_revocation_drops_late_result_but_not_usage():
    def revoke(_):
        provider.off()
        return reply()

    provider = Cloud(transport=httpx.MockTransport(revoke))
    allow(provider)
    with pytest.raises(ModelUnavailable):
        provider.generate(sample(), ["guard"])
    assert not provider.summary()["enabled"] and provider.summary()["tokens"] == 12


@pytest.mark.parametrize(
    "root",
    [
        "https://public.example/v1/../hidden",
        "https://public.example/./v1",
        "https://public.example/api//v2",
        "https://public.example\\@private.example",
    ],
)
def test_only_canonical_service_roots(root):
    with pytest.raises(ValueError):
        Cloud().configure(root, "chat", "example-value", 2, consent=True)


def test_http_uses_prechecked_address_and_original_tls_name(monkeypatch):
    from petforge_bridge.llm import cloud

    def fake(request):
        assert request.url.host == "1.1.1.1"
        assert request.headers["host"] == "provider.example"
        assert request.extensions["sni_hostname"] == "provider.example"
        return reply()

    s = cloud.Settings("https://provider.example/v1", "chat", 2, "example-value")
    data = cloud._call(s, {}, httpx.MockTransport(fake), address="1.1.1.1")
    assert data["usage"]["total_tokens"] == 12
