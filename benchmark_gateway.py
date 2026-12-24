"""Controlled in-process load and fault trials. Live inference is a separate workload."""

import argparse
import asyncio
import hashlib
import json
import logging
import time
from collections import Counter
from pathlib import Path

import httpx
import numpy as np
import psutil

from src.infergate import gateway
from src.infergate.llama import PAIR, Llama
from src.infergate.ollama import IMPORTED_SHA256, OLLAMA_PAIR, TEMPLATE

OUTPUT = Path("artifacts")
QUIZ = "Which is a planet?\nA. Earth\nB. Sun"
TOKEN = "synthetic-benchmark-key"


class Stub:
    def __init__(self):
        self.delay = 0
        self.fault = None
        self.calls = Counter()

    async def handle(self, request):
        path = request.url.path
        primary = request.url.port != OLLAMA_PAIR[0].port
        alias = next(
            (model.alias for model in PAIR if model.port == request.url.port), None
        )
        if path == "/props":
            return httpx.Response(
                200, json={"default_generation_settings": {"n_ctx": 2048}}
            )
        if path == "/v1/models":
            return httpx.Response(200, json={"data": [{"id": alias}]})
        if path == "/apply-template":
            return httpx.Response(200, json={"prompt": "fixture"})
        if path == "/tokenize":
            return httpx.Response(200, json={"tokens": [1, 2, 3]})
        if path == "/api/show":
            return httpx.Response(
                200,
                json={
                    "modelfile": f'FROM sha256-{IMPORTED_SHA256["0.5.gguf"]}\nTEMPLATE "{TEMPLATE}"',
                    "template": TEMPLATE,
                },
            )
        self.calls["primary" if primary else "alternate"] += 1
        fault = (
            self.fault
            if primary
            else ("refused" if self.fault == "exhausted" else None)
        )
        if fault in ("refused", "exhausted"):
            raise httpx.ConnectError("fixture refusal")
        if fault == "slow_read":
            await asyncio.sleep(0.01)
            raise httpx.ReadTimeout("fixture timeout after send")
        if fault in ("429", "401"):
            return httpx.Response(int(fault), headers={"Retry-After": "1"})
        if fault == "malformed":
            return httpx.Response(200, content=b"not JSON")
        await asyncio.sleep(self.delay)
        if not primary:
            return httpx.Response(
                200,
                json={
                    "model": "infergate/qwen2.5-0.5b-instruct:day6",
                    "created_at": "2026-12-24T00:00:00Z",
                    "done": True,
                    "done_reason": "stop",
                    "message": {"content": "A"},
                    "prompt_eval_count": 3,
                    "eval_count": 1,
                },
            )
        return httpx.Response(
            200,
            json={
                "model": alias,
                "created": 0,
                "choices": [{"message": {"content": "A"}, "finish_reason": "stop"}],
                "usage": {
                    "prompt_tokens": 3,
                    "completion_tokens": 1,
                    "total_tokens": 4,
                },
            },
        )


class FixtureRouter:
    def decision(self, prompt):
        return False, 0.0


def percentiles(values):
    return {
        name: float(np.percentile(values, value))
        for name, value in (("p50", 50), ("p95", 95), ("p99", 99))
    }


async def wave(send, count, concurrency):
    timings = []
    statuses = Counter()
    jobs = iter(range(count))

    async def worker():
        for _ in jobs:
            t = time.perf_counter()
            result = await send()
            timings.append((time.perf_counter() - t) * 1000)
            statuses[result.status_code] += 1

    start = time.perf_counter()
    await asyncio.gather(*(worker() for _ in range(concurrency)))
    return {
        "n": count,
        "latency_ms": percentiles(timings),
        "rps": count / (time.perf_counter() - start),
        "status": dict(statuses),
    }


async def synthetic(trial):
    import os
    from unittest.mock import patch

    stub = Stub()
    headers = {"authorization": f"Bearer {TOKEN}"}
    manual = {"model": PAIR[0].alias, "messages": [{"role": "user", "content": QUIZ}]}
    auto = {**manual, "model": gateway.AUTO}
    profile = {
        "INFERGATE_KEY_SHA256": hashlib.sha256(TOKEN.encode()).hexdigest(),
        "INFERGATE_REQUESTS_PER_MINUTE": "1000000",
        "INFERGATE_INFLIGHT": "16",
        "INFERGATE_OLLAMA": "1",
    }
    events = {}
    original_emit = gateway.emit

    def capture(request_id, status, elapsed_ms, fields):
        original_emit(request_id, status, elapsed_ms, fields)
        events[request_id] = (elapsed_ms, fields.copy())

    report = {
        "kind": "synthetic in-process ASGI",
        "trial": trial,
        "profile": {k: v for k, v in profile.items() if k != "INFERGATE_KEY_SHA256"},
        "load": [],
        "faults": {},
    }
    from contextlib import nullcontext

    loading = (
        patch.object(gateway, "load_frozen", side_effect=FileNotFoundError)
        if trial
        else nullcontext()
    )
    with (
        patch.dict(os.environ, profile),
        loading,
        patch.object(gateway, "emit", capture),
        patch("src.infergate.operations.LOGGER.handlers", [logging.NullHandler()]),
    ):
        async with gateway.lifespan(gateway.app):
            state = gateway.app.state
            if trial:
                state.router = FixtureRouter()
            elif state.router is None:
                raise RuntimeError(
                    "Full synthetic benchmark needs the frozen encoder and scorer"
                )
            async with (
                httpx.AsyncClient(
                    transport=httpx.MockTransport(stub.handle)
                ) as upstream,
                httpx.AsyncClient(
                    transport=httpx.ASGITransport(app=gateway.app),
                    base_url="http://fixture",
                ) as client,
            ):
                state.backend = Llama(upstream, None)
                state.ollama.client = upstream

                async def direct():
                    return await upstream.post(
                        PAIR[0].url + "/v1/chat/completions", json=manual
                    )

                async def send(body=manual, auth=headers):
                    return await client.post(
                        "/v1/chat/completions", json=body, headers=auth
                    )

                for delay in (0, 0.1):
                    stub.delay = delay
                    for name, operation in (
                        ("direct", direct),
                        ("manual", send),
                        ("auto", lambda: send(auto)),
                    ):
                        for concurrency in (1, 4, 16):
                            for rep in range(1 if trial else 3):
                                await wave(operation, 2 if trial else 50, concurrency)
                                events.clear()
                                metrics = await wave(
                                    operation, 8 if trial else 1000, concurrency
                                )
                                metrics.update(
                                    delay_ms=delay * 1000,
                                    mode=name,
                                    concurrency=concurrency,
                                    repeat=rep + 1,
                                    rss_bytes=psutil.Process().memory_info().rss,
                                )
                                if events:
                                    metrics["spans_ms"] = {
                                        key: percentiles(
                                            [f.get(key, 0) for _, f in events.values()]
                                        )
                                        for key in (
                                            "queue_ms",
                                            "encoder_ms",
                                            "generation_ms",
                                        )
                                    }
                                    metrics["spans_ms"]["gateway_non_generation"] = (
                                        percentiles(
                                            [
                                                max(
                                                    0,
                                                    elapsed - f.get("generation_ms", 0),
                                                )
                                                for elapsed, f in events.values()
                                            ]
                                        )
                                    )
                                if metrics["status"] != {200: metrics["n"]}:
                                    raise RuntimeError(
                                        f"Load cell encountered errors {metrics}"
                                    )
                                report["load"].append(metrics)
                    print(
                        f"Synthetic load completed at {delay * 1000:g} ms backend delay",
                        flush=True,
                    )
                stub.delay = 0
                for fault, expected, retries in (
                    ("refused", 200, True),
                    ("429", 429, False),
                    ("401", 502, False),
                    ("malformed", 502, False),
                    ("slow_read", 504, False),
                    ("exhausted", 503, True),
                ):
                    stub.fault = fault
                    stub.calls.clear()
                    count = 3 if trial else 100
                    stats = await wave(
                        lambda: send(
                            manual, {**headers, "x-infergate-fallback": "same-model"}
                        ),
                        count,
                        1,
                    )
                    if (
                        stats["status"] != {expected: count}
                        or stub.calls["alternate"] != int(retries) * count
                    ):
                        raise RuntimeError(f"Unexpected recovery behavior for {fault}")
                    report["faults"][fault] = {**stats, "attempts": dict(stub.calls)}
    OUTPUT.mkdir(exist_ok=True)
    path = OUTPUT / ("synthetic-trial.json" if trial else "synthetic-full.json")
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(path, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--full", action="store_true")
    asyncio.run(synthetic(not parser.parse_args().full))
