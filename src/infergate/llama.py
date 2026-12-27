"""Loopback llama.cpp deployments for the pinned Day 4 model pair."""

import os
import re
from dataclasses import dataclass
from datetime import date

import httpx

from assets import FILES


@dataclass(frozen=True)
class Deployment:
    alias: str
    port: int
    file: str
    context: int = 2048
    backend: str = "llama.cpp"
    verified_on: date = date(2026, 12, 22)

    @property
    def url(self):
        setting = {
            18320: "INFERGATE_LLAMA_SMALL_HOST",
            18321: "INFERGATE_LLAMA_LARGE_HOST",
            18434: "INFERGATE_OLLAMA_HOST",
        }.get(self.port)
        host = os.environ.get(setting, "127.0.0.1") if setting else "127.0.0.1"
        if not re.fullmatch(r"[a-zA-Z0-9.-]+", host) or host in (".", ".."):
            raise ValueError(f"Invalid hostname for {setting}")
        return f"http://{host}:{self.port}"

    @property
    def sha256(self):
        return FILES[self.file][1]


PAIR = (
    Deployment("qwen2.5-0.5b-instruct", 18320, "0.5.gguf"),
    Deployment("qwen2.5-1.5b-instruct", 18321, "1.5.gguf"),
)


class GatewayError(Exception):
    def __init__(self, status, message, *, pre_send=False, retry_after=None):
        self.status = status
        self.message = message
        self.pre_send = pre_send
        self.retry_after = retry_after


class Llama:
    def __init__(self, client, template):
        self.client = client
        self.template = template

    async def available(self, deployment, *, expose_refusal=False):
        try:
            props = (
                (await self.client.get(deployment.url + "/props"))
                .raise_for_status()
                .json()
            )
            models = (
                (await self.client.get(deployment.url + "/v1/models"))
                .raise_for_status()
                .json()
            )
            return (
                any(model["id"] == deployment.alias for model in models["data"])
                and (self.template is None or props["chat_template"] == self.template)
                and props["default_generation_settings"]["n_ctx"] == deployment.context
            )
        except (httpx.ConnectError, httpx.ConnectTimeout):
            if expose_refusal:
                raise GatewayError(
                    503, "Backend connection unavailable", pre_send=True
                ) from None
            return False
        except (httpx.HTTPError, KeyError, ValueError, TypeError):
            return False

    async def post(self, deployment, path, body, *, timeout=None):
        options = {} if timeout is None else {"timeout": timeout}
        try:
            return (
                (await self.client.post(deployment.url + path, json=body, **options))
                .raise_for_status()
                .json()
            )
        except (httpx.ConnectError, httpx.ConnectTimeout):
            raise GatewayError(
                503, "Backend connection unavailable", pre_send=True
            ) from None
        except httpx.TimeoutException:
            raise GatewayError(504, "Inference backend timed out") from None
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            if status in (429, 503):
                raise GatewayError(
                    status, "Inference backend temporarily unavailable"
                ) from None
            raise GatewayError(502, "Inference backend rejected the request") from None
        except (httpx.HTTPError, ValueError):
            raise GatewayError(502, "Inference backend request failed") from None

    async def fits(self, deployment, messages, output):
        rendered = await self.post(
            deployment, "/apply-template", {"messages": messages}
        )
        try:
            prompt = rendered["prompt"]
            counts = await self.post(
                deployment,
                "/tokenize",
                {
                    "content": prompt,
                    "add_special": True,
                    "parse_special": True,
                },
            )
            return len(counts["tokens"]) + output <= deployment.context
        except (TypeError, KeyError):
            raise GatewayError(502, "Invalid inference backend response") from None

    async def generate(self, deployment, request, request_id):
        raw = await self.post(deployment, "/v1/chat/completions", request)
        try:
            served = raw["model"]
            (choice,) = raw["choices"]
            text = choice["message"]["content"]
            finish = choice["finish_reason"]
            if (
                served != deployment.alias
                or not isinstance(text, str)
                or finish not in ("stop", "length")
            ):
                raise ValueError()
            response = {
                "id": f"chatcmpl-{request_id}",
                "object": "chat.completion",
                "created": int(raw["created"]),
                "model": served,
                "choices": [
                    {
                        "index": 0,
                        "message": {"role": "assistant", "content": text},
                        "finish_reason": finish,
                    }
                ],
            }
            if raw.get("usage") is not None:
                response["usage"] = {
                    name: int(raw["usage"][name])
                    for name in (
                        "prompt_tokens",
                        "completion_tokens",
                        "total_tokens",
                    )
                }
            return response
        except (TypeError, KeyError, ValueError, OverflowError):
            raise GatewayError(502, "Invalid inference backend response") from None
