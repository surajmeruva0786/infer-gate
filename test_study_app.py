import json

import httpx
import pytest
from openai import OpenAI

from examples.study_app import FOLLOW_UP, LARGE, QUESTION, SMALL, rehearse


@pytest.mark.parametrize("outage", [False, True])
def test_study_flow_keeps_history_and_switches_only_after_explicit_selection(
    outage, capsys
):
    requests = []

    def respond(request):
        assert request.headers["authorization"] == "Bearer fixture"
        if request.url.path == "/v1/models":
            return httpx.Response(200, json={"data": [{"id": SMALL}, {"id": LARGE}]})
        assert request.url.path == "/v1/chat/completions"
        body = json.loads(request.content)
        requests.append(body)
        assert body["stream"] is False
        assert "x-infergate-fallback" not in request.headers
        if outage and body["model"] == SMALL:
            return httpx.Response(
                503,
                headers={"x-request-id": "outage"},
                json={"error": {"message": "No eligible inference backend"}},
            )
        return httpx.Response(
            200,
            headers={
                "x-request-id": "completed",
                "x-infergate-backend": "llama.cpp",
                "x-infergate-fallback": "none",
            },
            json={
                "model": body["model"],
                "choices": [{"message": {"content": "It reflects sunlight."}}],
            },
        )

    transport = httpx.MockTransport(respond)
    with OpenAI(
        base_url="http://localhost/v1",
        api_key="fixture",
        max_retries=0,
        http_client=httpx.Client(transport=transport),
    ) as client:
        rehearse(client, outage)

    assert requests[-1]["messages"] == [{"role": "user", "content": QUESTION}]
    if outage:
        assert [body["model"] for body in requests] == [SMALL, LARGE]
        output = capsys.readouterr().out
        assert "selected model is unavailable" in output
        assert "Request ID outage" in output
    else:
        assert [body["model"] for body in requests] == [SMALL, SMALL, LARGE]
        assert requests[1]["messages"] == [
            {"role": "user", "content": QUESTION},
            {"role": "assistant", "content": "It reflects sunlight."},
            {"role": "user", "content": FOLLOW_UP},
        ]
