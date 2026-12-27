import hashlib

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("onnxruntime")

from fastapi.testclient import TestClient

from src.infergate import gateway
from src.infergate.llama import PAIR

TOKEN = "fixture-token"
AUTH = {"Authorization": f"Bearer {TOKEN}"}
MANUAL = {"model": PAIR[0].alias, "messages": [{"role": "user", "content": "Hello"}]}
QUIZ = {
    "model": gateway.AUTO,
    "messages": [{"role": "user", "content": "Which is a planet?\nA. Earth\nB. Sun"}],
}


class Backend:
    def __init__(self):
        self.live = set(PAIR)
        self.context_ok = True
        self.requests = []

    async def available(self, model):
        return model in self.live

    async def fits(self, model, messages, output):
        return self.context_ok

    async def generate(self, model, request, request_id):
        self.requests.append(request)
        return {"model": model.alias}


@pytest.fixture
def api(monkeypatch):
    monkeypatch.delenv("INFERGATE_MANUAL_ONLY", raising=False)
    monkeypatch.setenv(
        "INFERGATE_KEY_SHA256", hashlib.sha256(TOKEN.encode()).hexdigest()
    )

    def missing():
        raise FileNotFoundError()

    monkeypatch.setattr(gateway, "load_frozen", missing)
    with TestClient(gateway.app) as client:
        backend = Backend()
        gateway.app.state.backend = backend
        yield client, backend


def chat(client, payload):
    return client.post("/v1/chat/completions", headers=AUTH, json=payload)


def test_manual_only_is_ready_without_loading_a_policy(monkeypatch):
    monkeypatch.setenv("INFERGATE_MANUAL_ONLY", "1")
    monkeypatch.setenv(
        "INFERGATE_KEY_SHA256", hashlib.sha256(TOKEN.encode()).hexdigest()
    )
    monkeypatch.setattr(
        gateway,
        "load_frozen",
        lambda: pytest.fail("manual mode loaded a frozen policy"),
    )
    with TestClient(gateway.app) as client:
        gateway.app.state.backend = Backend()
        assert client.get("/ready").status_code == 200
        listed = client.get("/v1/models", headers=AUTH).json()["data"]
        assert {m["id"] for m in listed} == {m.alias for m in PAIR}
        assert chat(client, MANUAL).status_code == 200
        assert chat(client, QUIZ).status_code == 503


def test_manual_strict_schema_and_auth(api):
    client, backend = api
    assert client.get("/health").status_code == 200
    assert client.get("/v1/models").status_code == 401
    assert len(client.get("/v1/models", headers=AUTH).json()["data"]) == 3
    for extra in ({"tools": []}, {"stream": True}, {"stream": 0}, {"temperature": "0"}):
        response = chat(client, {**MANUAL, **extra})
        assert response.status_code == 400
        assert "Hello" not in response.text
        assert response.headers["x-request-id"]
    assert (
        chat(
            client, {**MANUAL, "messages": [{"role": "user", "content": []}]}
        ).status_code
        == 400
    )
    assert chat(client, MANUAL).json()["model"] == PAIR[0].alias
    assert "grammar" not in backend.requests[-1]
    backend.context_ok = False
    assert chat(client, MANUAL).status_code == 400
    assert len(backend.requests) == 1


def test_missing_router_and_single_eligible_model(api):
    client, backend = api
    assert client.get("/ready").status_code == 503
    assert chat(client, QUIZ).status_code == 503

    class Router:
        def decision(self, prompt):
            assert prompt.endswith("Answer with only the letter of the correct choice.")
            return True, 0.5

    gateway.app.state.router = Router()
    assert client.get("/ready").status_code == 200
    assert chat(client, {**QUIZ, "max_tokens": 16}).status_code == 400
    assert (
        chat(
            client, {**QUIZ, "messages": [{"role": "user", "content": "No choices"}]}
        ).status_code
        == 400
    )
    result = chat(client, QUIZ)
    assert result.json()["model"] == PAIR[1].alias
    assert result.headers["x-infergate-routing"] == "frozen_policy"
    assert backend.requests[-1]["grammar"] == "root ::= [AB]"
    assert backend.requests[-1]["max_tokens"] == 8
    backend.live = {PAIR[0]}
    forced = chat(client, QUIZ)
    assert forced.json()["model"] == PAIR[0].alias
    assert forced.headers["x-infergate-routing"] == "only_eligible_model"
    assert chat(client, {**MANUAL, "model": PAIR[1].alias}).status_code == 503


def test_body_size_limit(api):
    client, backend = api
    response = client.post(
        "/v1/chat/completions", headers=AUTH, content=b"A" * (gateway.BODY_LIMIT + 1)
    )
    assert response.status_code == 413
    assert not backend.requests


def test_authenticated_quota_and_log_redaction(api, monkeypatch):
    from src.infergate.operations import Quota

    client, _ = api
    events = []
    monkeypatch.setattr(gateway, "emit", lambda *record: events.append(record))
    gateway.app.state.quota = Quota(1)
    invalid = {**MANUAL, "unknown_secret_field": "private-input-123"}
    assert chat(client, invalid).status_code == 400
    rejected = chat(client, MANUAL)
    assert rejected.status_code == 429
    assert int(rejected.headers["retry-after"]) >= 1
    assert client.post("/v1/chat/completions", json=MANUAL).status_code == 401
    assert [e[1] for e in events] == [400, 429, 401]
    assert "client" in events[0][-1] and "client" not in events[-1][-1]
    assert all(
        secret not in repr(events)
        for secret in (TOKEN, "Hello", "private-input-123", "authorization")
    )
