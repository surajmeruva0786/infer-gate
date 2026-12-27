"""Day 4 authenticated OpenAI-compatible text gateway."""

import asyncio
import hashlib
import hmac
import json
import os
import re
import time
import uuid
from contextlib import asynccontextmanager
from typing import Literal

import httpx
from fastapi import FastAPI, Request
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from starlette.concurrency import run_in_threadpool
from starlette.responses import JSONResponse

from arc import render
from assets import ROOT, digest
from policy import Router, load_frozen
from src.infergate.llama import PAIR, GatewayError, Llama
from src.infergate.ollama import OLLAMA_PAIR, Ollama
from src.infergate.operations import Quota, client_id, emit, setting

AUTO = "infergate/auto"
BODY_LIMIT = 64 * 1024


class Message(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    role: Literal["system", "user", "assistant"]
    content: str = Field(min_length=1)


class Chat(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    model: str
    messages: list[Message] = Field(min_length=1, max_length=64)
    temperature: float | None = Field(default=None, ge=0, le=2)
    max_tokens: int | None = Field(default=None, ge=1, le=2048)
    stream: Literal[False] = False


def quiz(content):
    lines = content.strip().splitlines()
    first = next(
        (i for i, line in enumerate(lines) if line.startswith("A. ")), len(lines)
    )
    stem = "\n".join(lines[:first]).strip()
    options = [re.fullmatch(r"([A-Z])\. (\S.*)", line) for line in lines[first:]]
    if (
        not stem
        or not 2 <= len(options) <= 26
        or any(match is None for match in options)
    ):
        raise GatewayError(
            400,
            "Provide a question followed by one choice per line, starting with A. and B.",
        )
    labels = [match[1] for match in options]
    if labels != [chr(65 + i) for i in range(len(labels))]:
        raise GatewayError(400, "Choice letters must run consecutively from A.")
    prompt, letters, _ = render(
        {
            "question": stem,
            "choices": {"label": labels, "text": [match[2] for match in options]},
            "answerKey": "A",
        }
    )
    return prompt, letters


@asynccontextmanager
async def lifespan(app):
    key = os.environ.get("INFERGATE_KEY_SHA256", "")
    if re.fullmatch(r"[a-fA-F0-9]{64}", key) is None:
        raise RuntimeError("Configure INFERGATE_KEY_SHA256 before starting the gateway")
    app.state.key = bytes.fromhex(key)
    app.state.client_id = client_id(app.state.key)
    app.state.quota = Quota(setting("INFERGATE_REQUESTS_PER_MINUTE", 30))
    app.state.body_limit = setting("INFERGATE_BODY_LIMIT", BODY_LIMIT)
    app.state.generation_slots = asyncio.Semaphore(setting("INFERGATE_INFLIGHT", 2))
    app.state.policy_version = None
    app.state.router = None
    app.state.manual_only = os.environ.get("INFERGATE_MANUAL_ONLY") == "1"
    template = None
    if not app.state.manual_only:
        try:
            bundle, freeze = load_frozen()
            path = ROOT / (freeze["collection"] + ".json")
            if digest(path) != freeze["collection"]:
                raise ValueError("Collection configuration digest mismatch")
            collection = json.loads(path.read_text(encoding="utf-8"))
            template = collection["template"]
            app.state.router = Router(bundle)
            app.state.policy_version = freeze["policy"][:12]
        except (OSError, ValueError, KeyError, RuntimeError):
            pass
    app.state.routing_slot = asyncio.Semaphore(1)
    async with httpx.AsyncClient(
        timeout=httpx.Timeout(10, connect=2), trust_env=False
    ) as client:
        app.state.backend = Llama(client, template)
        app.state.ollama = (
            Ollama(client) if os.environ.get("INFERGATE_OLLAMA") == "1" else None
        )
        yield


app = FastAPI(lifespan=lifespan)


@app.middleware("http")
async def request_id(request, call_next):
    request.state.id = uuid.uuid4().hex
    request.state.metrics = {}
    started = time.perf_counter()
    status = 499
    try:
        response = await call_next(request)
        status = response.status_code
    except Exception:  # noqa: BLE001 - HTTP boundary keeps arbitrary exception text private.
        status = 500
        response = JSONResponse(
            {"error": {"message": "Internal gateway error", "type": "server_error"}},
            500,
        )
    finally:
        emit(
            request.state.id,
            status,
            (time.perf_counter() - started) * 1000,
            request.state.metrics,
        )
    response.headers["x-request-id"] = request.state.id
    return response


@app.exception_handler(GatewayError)
async def error_handler(_request, exc):
    kind = "invalid_request_error" if exc.status < 500 else "server_error"
    headers = {"WWW-Authenticate": "Bearer"} if exc.status == 401 else {}
    if exc.retry_after is not None:
        headers["Retry-After"] = str(exc.retry_after)
    return JSONResponse(
        {"error": {"message": exc.message, "type": kind}}, exc.status, headers=headers
    )


def authenticate(request):
    scheme, _, value = request.headers.get("authorization", "").partition(" ")
    if (
        scheme.lower() != "bearer"
        or not value
        or not hmac.compare_digest(
            hashlib.sha256(value.encode()).digest(), request.app.state.key
        )
    ):
        raise GatewayError(401, "Valid bearer authentication required")
    request.state.metrics["client"] = request.app.state.client_id
    request.app.state.quota.consume()


async def parse_chat(request):
    body = bytearray()
    async for chunk in request.stream():
        if len(body) + len(chunk) > request.app.state.body_limit:
            raise GatewayError(413, "Request body exceeds the configured size limit")
        body.extend(chunk)
    try:
        parsed = Chat.model_validate_json(body)
        if json.loads(body).get("stream", False) is not False:
            raise ValueError()
        return parsed
    except (ValidationError, ValueError):
        raise GatewayError(400, "Invalid chat request or unsupported field") from None


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/ready")
async def ready(request: Request):
    state = request.app.state
    available = (state.manual_only or state.router is not None) and any(
        await asyncio.gather(*(state.backend.available(model) for model in PAIR))
    )
    return JSONResponse(
        {"status": "ready" if available else "unavailable"}, 200 if available else 503
    )


@app.get("/v1/models")
async def models(request: Request):
    authenticate(request)
    deployed = (*PAIR, *OLLAMA_PAIR) if request.app.state.ollama else PAIR
    automatic = () if request.app.state.manual_only else (AUTO,)
    return {
        "object": "list",
        "data": [
            {"id": alias, "object": "model", "created": 0, "owned_by": "infergate"}
            for alias in (*automatic, *(model.alias for model in deployed))
        ],
    }


@app.post("/v1/chat/completions")
async def completions(request: Request):
    authenticate(request)
    try:
        async with asyncio.timeout(30):
            chat = await parse_chat(request)
            queued = time.perf_counter()
            return await while_connected(request, admitted(request, chat, queued))
    except TimeoutError:
        raise GatewayError(504, "Request deadline exceeded") from None


async def admitted(request, chat, queued):
    metrics = request.state.metrics
    metrics.update(
        mode="auto" if chat.model == AUTO else "manual", attempts=0, fallback="none"
    )
    try:
        async with request.app.state.generation_slots:
            metrics["queue_ms"] = round((time.perf_counter() - queued) * 1000, 3)
            return await complete(request, chat)
    finally:
        metrics.setdefault("queue_ms", round((time.perf_counter() - queued) * 1000, 3))


async def while_connected(request, operation):
    async def disconnect():
        while (await request.receive())["type"] != "http.disconnect":
            pass

    work = asyncio.create_task(operation)
    watch = asyncio.create_task(disconnect())
    try:
        done, _ = await asyncio.wait((work, watch), return_when=asyncio.FIRST_COMPLETED)
        if work in done:
            return work.result()
        watch.result()
        raise GatewayError(499, "Client disconnected")
    finally:
        for task in (watch, work):
            if not task.done():
                task.cancel()
        await asyncio.gather(watch, work, return_exceptions=True)


async def generate(request, backend, deployment, payload):
    metrics = request.state.metrics
    metrics["attempts"] += 1
    metrics.update(model=deployment.alias, backend=deployment.backend)
    started = time.perf_counter()
    try:
        response = await backend.generate(deployment, payload, request.state.id)
        usage = response.get("usage", {})
        for key in ("prompt_tokens", "completion_tokens", "total_tokens"):
            if type(usage.get(key)) is int:
                metrics[key] = usage[key]
        return response
    finally:
        elapsed = (time.perf_counter() - started) * 1000
        metrics["generation_ms"] = round(metrics.get("generation_ms", 0) + elapsed, 3)


async def complete(request, chat):
    state = request.app.state
    automatic = chat.model == AUTO
    requested_fallback = request.headers.get("x-infergate-fallback")
    deployed = (*PAIR, *OLLAMA_PAIR) if state.ollama else PAIR
    candidates = [
        model
        for model in deployed
        if (model in PAIR if automatic else model.alias == chat.model)
    ]
    if not candidates:
        raise GatewayError(400, "Unknown model alias")
    if requested_fallback is not None and (
        requested_fallback != "same-model"
        or automatic
        or candidates[0] not in PAIR
        or state.ollama is None
    ):
        raise GatewayError(
            400,
            "Same-model fallback requires an enabled Ollama adapter and a manual llama.cpp alias",
        )
    if automatic:
        request.state.metrics["policy"] = state.policy_version
        if (
            len(chat.messages) != 1
            or chat.messages[0].role != "user"
            or chat.temperature not in (None, 0)
            or chat.max_tokens not in (None, 8)
        ):
            raise GatewayError(
                400,
                "Automatic mode requires one quiz user message, temperature 0 and max_tokens 8",
            )
        prompt, letters = quiz(chat.messages[0].content)
        if state.router is None:
            raise GatewayError(503, "Frozen router is unavailable")
        messages = [{"role": "user", "content": prompt}]
        output = 8
        settings = {"temperature": 0, "seed": 17, "grammar": f"root ::= [{letters}]"}
    else:
        messages = [message.model_dump() for message in chat.messages]
        output = chat.max_tokens or 128
        settings = {} if chat.temperature is None else {"temperature": chat.temperature}

    if not automatic:
        selected = candidates[0]
        payload = {
            "messages": messages,
            "max_tokens": output,
            "stream": False,
            **settings,
        }
        return await manual(request, selected, payload, requested_fallback is not None)

    backend = state.backend
    live = [
        model
        for model, available in zip(
            candidates,
            await asyncio.gather(*(backend.available(model) for model in candidates)),
        )
        if available
    ]
    if not live:
        raise GatewayError(503, "No eligible inference backend")
    eligible = []
    for model in live:
        try:
            if await backend.fits(model, messages, output):
                eligible.append(model)
        except GatewayError:
            if len(live) == 1:
                raise
    if not eligible:
        raise GatewayError(
            503,
            "No model can serve the request within its context",
        )
    selected = eligible[0]
    if len(eligible) == 1:
        reason = "only_eligible_model"
    else:
        async with state.routing_slot:
            started = time.perf_counter()
            use_large, gain = await run_in_threadpool(state.router.decision, prompt)
            request.state.metrics["encoder_ms"] = round(
                (time.perf_counter() - started) * 1000, 3
            )
            if gain is not None:
                request.state.metrics["gain"] = gain
        selected = PAIR[int(use_large)]
        reason = "frozen_policy"
    request.state.metrics["reason"] = reason
    response = await generate(
        request,
        backend,
        selected,
        {
            "model": selected.alias,
            "messages": messages,
            "max_tokens": output,
            "stream": False,
            **settings,
        },
    )
    return JSONResponse(
        response,
        headers={
            "x-infergate-routing": reason,
            "x-infergate-backend": selected.backend,
            "x-infergate-fallback": "none",
        },
    )


async def serve_manual(request, backend, selected, payload, *, expose_refusal=False):
    request.state.metrics.update(model=selected.alias, backend=selected.backend)
    available = (
        await backend.available(selected, expose_refusal=True)
        if expose_refusal
        else await backend.available(selected)
    )
    if not available:
        raise GatewayError(503, "No eligible inference backend")
    if not await backend.fits(selected, payload["messages"], payload["max_tokens"]):
        raise GatewayError(400, "No model can serve the request within its context")
    return await generate(
        request, backend, selected, {**payload, "model": selected.alias}
    )


async def manual(request, selected, payload, allow_fallback):
    state = request.app.state
    backend = state.ollama if selected in OLLAMA_PAIR else state.backend
    reason = "none"
    request.state.metrics["reason"] = "manual"
    try:
        response = await serve_manual(
            request, backend, selected, payload, expose_refusal=allow_fallback
        )
    except GatewayError as error:
        if not allow_fallback or not error.pre_send:
            raise
        selected = OLLAMA_PAIR[PAIR.index(selected)]
        reason = "same_model_pre_send"
        request.state.metrics["fallback"] = reason
        response = await serve_manual(request, state.ollama, selected, payload)
    return JSONResponse(
        response,
        headers={
            "x-infergate-routing": "manual",
            "x-infergate-backend": selected.backend,
            "x-infergate-fallback": reason,
        },
    )
