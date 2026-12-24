"""Paired end-to-end timing with the pinned runtimes and an independent Ollama sample."""

import json
import random
import time
from pathlib import Path

import httpx
import numpy as np

from collect import held_out_items
from scripts.run_gateway import BASE
from src.infergate.llama import PAIR
from src.infergate.ollama import OLLAMA_PAIR


def run(key, trial, startup_ms):
    rng = random.Random(17)
    rows = list(held_out_items())
    pairs = rng.sample(rows, 4 if trial else 200)
    samples = []
    headers = {"Authorization": f"Bearer {key}"}
    with httpx.Client(timeout=40, trust_env=False) as client:

        def request(mode, prompt, letters):
            model = PAIR[1]
            content = prompt.rsplit("\n", 1)[0] if mode == "auto" else prompt
            data = {
                "messages": [{"role": "user", "content": content}],
                "temperature": 0,
                "max_tokens": 8,
            }
            if mode == "direct":
                endpoint = model.url + "/v1/chat/completions"
                data.update(model=model.alias, seed=17, grammar=f"root ::= [{letters}]")
            else:
                endpoint = BASE + "/v1/chat/completions"
                data["model"] = {
                    "auto": "infergate/auto",
                    "manual": model.alias,
                    "ollama": OLLAMA_PAIR[1].alias,
                }[mode]
            t = time.perf_counter()
            response = client.post(
                endpoint, json=data, headers={} if mode == "direct" else headers
            )
            elapsed = (time.perf_counter() - t) * 1000
            response.raise_for_status()
            body = response.json()
            return {
                "mode": mode,
                "ms": elapsed,
                "choice": body["choices"][0]["message"]["content"],
                "model": body["model"],
                "usage": body.get("usage"),
            }

        # Warm the small canonical deployment explicitly too.
        client.post(
            PAIR[0].url + "/v1/chat/completions",
            json={
                "model": PAIR[0].alias,
                "messages": [{"role": "user", "content": "Say hello."}],
                "max_tokens": 8,
            },
        ).raise_for_status()
        for mode in ("direct", "manual", "auto"):
            request(mode, pairs[0][1], pairs[0][2])
        for repeat in range(1 if trial else 3):
            for i, (_, prompt, letters, answer) in enumerate(pairs):
                modes = ["direct", "manual", "auto"]
                rng.shuffle(modes)
                for mode in modes:
                    sample = request(mode, prompt, letters)
                    text = sample.pop("choice")
                    samples.append(
                        {
                            **sample,
                            "repeat": repeat,
                            "index": i,
                            "correct": text.strip() == answer,
                        }
                    )
        request("ollama", pairs[0][1], pairs[0][2])
        for i, (_, prompt, letters, answer) in enumerate(pairs):
            sample = request("ollama", prompt, letters)
            text = sample.pop("choice")
            samples.append(
                {**sample, "repeat": 0, "index": i, "correct": text.strip() == answer}
            )
    summary = {}
    for mode in ("direct", "manual", "auto", "ollama"):
        times = [row["ms"] for row in samples if row["mode"] == mode]
        summary[mode] = {
            "count": len(times),
            "mean_ms": float(np.mean(times)),
            "p50_ms": float(np.percentile(times, 50)),
            "p95_ms": float(np.percentile(times, 95)),
        }
    output = Path("artifacts") / ("live-trial.json" if trial else "live-full.json")
    output.parent.mkdir(exist_ok=True)
    output.write_text(
        json.dumps(
            {
                "trial": trial,
                "startup_ms": startup_ms,
                "summary": summary,
                "samples": samples,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(output, summary, flush=True)
