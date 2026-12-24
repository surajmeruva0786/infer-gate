"""Compare pinned runtimes and demonstrate an opt-in live outage."""

import asyncio
import json
import random

import httpx

from assets import ROOT
from development import load
from scripts.run_gateway import BASE, stop
from src.infergate.llama import PAIR, Llama
from src.infergate.ollama import OLLAMA_PAIR, Ollama, render_chat


def fixtures():
    rows = load()
    rng = random.Random(17)
    return [
        prompt
        for subset in ("Easy", "Challenge")
        for prompt in rng.sample(
            [p for key, p, *_ in rows if key.startswith(f"train/{subset}/")], 25
        )
    ]


async def compare(client):
    llama, ollama = Llama(client, None), Ollama(client)
    prompts = fixtures()
    results = {}
    for primary, secondary in zip(PAIR, OLLAMA_PAIR):
        assert await ollama.available(secondary), (
            f"Ollama identity check failed for {secondary.alias}"
        )
        counts = {
            "paired": 0,
            "template_matches": 0,
            "valid_ollama": 0,
            "answer_matches": 0,
            "token_count_matches": 0,
        }
        for prompt in prompts:
            messages = [{"role": "user", "content": prompt}]
            options = [
                line[0]
                for line in prompt.splitlines()
                if len(line) >= 3 and line[0].isupper() and line[1:3] == ". "
            ]
            parts = await llama.post(primary, "/apply-template", {"messages": messages})
            if parts["prompt"] == render_chat(messages):
                counts["template_matches"] += 1
            common = {
                "messages": messages,
                "max_tokens": 8,
                "temperature": 0,
                "seed": 17,
                "stream": False,
            }
            lhs, rhs = await asyncio.gather(
                llama.generate(
                    primary,
                    {
                        **common,
                        "model": primary.alias,
                        "grammar": f"root ::= [{''.join(options)}]",
                    },
                    "parity",
                ),
                ollama.generate(secondary, common, "parity"),
            )
            a, b = (
                result["choices"][0]["message"]["content"].strip()
                for result in (lhs, rhs)
            )
            counts["paired"] += 1
            counts["valid_ollama"] += b in options
            counts["answer_matches"] += a == b
            counts["token_count_matches"] += lhs.get("usage") == rhs.get("usage")
        results[primary.alias] = counts
        print(primary.alias, counts, flush=True)
    return results


async def smoke(key, processes):
    async with httpx.AsyncClient(trust_env=False, timeout=40) as client:
        headers = {"Authorization": f"Bearer {key}"}
        opt_in = {**headers, "X-InferGate-Fallback": "same-model"}

        async def request(
            model, *, opted_in=False, content="Say hello in one sentence."
        ):
            return await client.post(
                BASE + "/v1/chat/completions",
                headers=opt_in if opted_in else headers,
                json={
                    "model": model,
                    "messages": [{"role": "user", "content": content}],
                    "max_tokens": 16,
                },
            )

        for primary, secondary in zip(PAIR, OLLAMA_PAIR):
            for deployment in (primary, secondary):
                result = await request(deployment.alias)
                assert result.is_success, (
                    deployment.alias,
                    result.status_code,
                    result.json(),
                )
                assert result.json()["model"] == deployment.alias
                assert result.headers["x-infergate-backend"] == deployment.backend
                assert result.headers["x-infergate-fallback"] == "none"

        results = await compare(client)
        stop(processes[0])
        refused = await request(PAIR[0].alias)
        assert refused.status_code == 503
        recovered = (await request(PAIR[0].alias, opted_in=True)).raise_for_status()
        assert recovered.json()["model"] == OLLAMA_PAIR[0].alias
        assert recovered.headers["x-infergate-fallback"] == "same_model_pre_send"
        assert recovered.headers["x-infergate-backend"] == "ollama"
        oversized = await request(PAIR[1].alias, opted_in=True, content="word " * 2500)
        assert oversized.status_code == 400
        report = {
            "comparisons": results,
            "no_opt_in": refused.status_code,
            "opt_in": recovered.status_code,
            "invalid_context": oversized.status_code,
        }
        path = ROOT / "day3" / "day6-runtime-report.json"
        path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(
            "Live refusal 503, same-model Ollama fallback 200, invalid context 400",
            flush=True,
        )


def verify(key, processes):
    asyncio.run(smoke(key, processes))
