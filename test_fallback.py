import asyncio
import hashlib

import pytest

pytest.importorskip("httpx")
pytest.importorskip("fastapi")
pytest.importorskip("onnxruntime")

import httpx
from fastapi.testclient import TestClient

from src.infergate import gateway
from src.infergate.llama import PAIR, GatewayError, Llama
from src.infergate.ollama import OLLAMA_PAIR, Ollama


@pytest.mark.parametrize(
    ("failure", "expected_status", "expected_alternates"),
    [
        (GatewayError(503, "connection", pre_send=True), 200, 1),
        (GatewayError(504, "ambiguous timeout"), 504, 0),
        (GatewayError(502, "permanent rejection"), 502, 0),
        (GatewayError(429, "unspecified rejection"), 429, 0),
    ],
)
def test_only_pre_send_failure_falls_back(
    monkeypatch, failure, expected_status, expected_alternates
):
    key = "test-key"
    monkeypatch.setenv("INFERGATE_KEY_SHA256", hashlib.sha256(key.encode()).hexdigest())
    monkeypatch.setenv("INFERGATE_OLLAMA", "1")
    monkeypatch.setattr(gateway, "load_frozen", lambda: ({}, {}))
    calls = []

    class Backend:
        async def available(self, model, **kwargs):
            return True

        async def fits(self, model, messages, output):
            return True

        async def generate(self, model, request, request_id):
            calls.append(model.alias)
            if model in PAIR:
                raise failure
            return {"model": model.alias}

    with TestClient(gateway.app) as client:
        gateway.app.state.backend = gateway.app.state.ollama = Backend()
        result = client.post(
            "/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {key}",
                "X-InferGate-Fallback": "same-model",
            },
            json={
                "model": PAIR[0].alias,
                "messages": [{"role": "user", "content": "Hello"}],
            },
        )
    assert result.status_code == expected_status
    assert calls == [PAIR[0].alias] + [OLLAMA_PAIR[0].alias] * expected_alternates


@pytest.mark.parametrize(
    ("error", "pre_send", "status"),
    [
        (httpx.ConnectError("refused"), True, 503),
        (httpx.ConnectTimeout("not connected"), True, 503),
        (httpx.ReadTimeout("possibly executed"), False, 504),
        (httpx.WriteError("possibly sent"), False, 502),
        (httpx.RemoteProtocolError("possibly executed"), False, 502),
    ],
)
def test_httpx_error_classification(error, pre_send, status):
    def fail(request):
        raise error

    async def check():
        async with httpx.AsyncClient(transport=httpx.MockTransport(fail)) as client:
            with pytest.raises(GatewayError) as raised:
                await Llama(client, None).post(PAIR[0], "/v1/chat/completions", {})
            assert raised.value.pre_send is pre_send
            assert raised.value.status == status

    asyncio.run(check())


def test_ollama_allows_cold_load_without_retrying_read_timeout():
    requests = []

    def fail(request):
        requests.append(request.extensions["timeout"])
        raise httpx.ReadTimeout("fixture")

    async def check():
        async with httpx.AsyncClient(transport=httpx.MockTransport(fail)) as client:
            with pytest.raises(GatewayError) as raised:
                await Ollama(client).generate(
                    OLLAMA_PAIR[0],
                    {
                        "messages": [{"role": "user", "content": "Hello"}],
                        "max_tokens": 8,
                    },
                    "fixture",
                )
        assert raised.value.status == 504 and not raised.value.pre_send
        assert [r["connect"] for r in requests] == [2]
        assert [r["read"] for r in requests] == [25]

    asyncio.run(check())
