"""Validate and summarize the completed Day 8 reports without request content."""

import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

import numpy as np

ARTIFACTS = Path("artifacts")


def review():
    paths = [ARTIFACTS / name for name in ("live-full.json", "synthetic-full.json")]
    live, synthetic = (json.loads(path.read_text(encoding="utf-8")) for path in paths)
    if live["trial"] or synthetic["trial"]:
        raise ValueError("The review requires the full runs")
    lanes = defaultdict(dict)
    for row in live["samples"]:
        key = (row["repeat"], row["index"])
        if key in lanes[row["mode"]]:
            raise ValueError("Duplicate live sample")
        lanes[row["mode"]][key] = row
    expected = {(repeat, index) for repeat in range(3) for index in range(200)}
    if (
        any(lanes[mode].keys() != expected for mode in ("direct", "manual", "auto"))
        or len(lanes["ollama"]) != 200
    ):
        raise ValueError("Incomplete live timing matrix")
    live_stats = {}
    for name, samples in lanes.items():
        rows = list(samples.values())
        times = [row["ms"] for row in rows]
        live_stats[name] = {
            "n": len(rows),
            "mean_ms": float(np.mean(times)),
            **{f"p{p}_ms": float(np.percentile(times, p)) for p in (50, 95, 99)},
            "correct": sum(row["correct"] for row in rows),
            "models": dict(Counter(row["model"] for row in rows)),
        }
    log_path = ARTIFACTS / "day8-live.log"
    events = defaultdict(list)
    for line in log_path.read_text(encoding="utf-8-sig").splitlines():
        if line.startswith("{"):
            event = json.loads(line)
            if "generation_ms" in event:
                mode = "ollama" if event["backend"] == "ollama" else event["mode"]
                events[mode].append(event)
    for mode, rows in events.items():
        count = live_stats[mode]["n"]
        if len(rows) < count:
            raise ValueError(f"Incomplete live gateway spans for {mode}")
        for field in ("generation_ms", "encoder_ms"):
            values = [row[field] for row in rows[-count:] if field in row]
            if values:
                live_stats[mode][field] = {
                    f"p{p}": float(np.percentile(values, p)) for p in (50, 95)
                }
    per_item = np.array(
        [
            np.mean(
                [
                    lanes["auto"][(r, i)]["ms"] - lanes["direct"][(r, i)]["ms"]
                    for r in range(3)
                ]
            )
            for i in range(200)
        ]
    )
    rng = np.random.default_rng(17)
    paired = {
        "mean_ms": float(per_item.mean()),
        "ci95_ms": np.quantile(
            per_item[rng.integers(0, len(per_item), size=(2000, len(per_item)))].mean(
                axis=1
            ),
            [0.025, 0.975],
        ).tolist(),
    }
    grouped = defaultdict(list)
    for entry in synthetic["load"]:
        grouped[(entry["delay_ms"], entry["mode"], entry["concurrency"])].append(entry)
    if len(grouped) != 18 or any(
        sorted(cell["repeat"] for cell in cells) != [1, 2, 3]
        or any(cell["n"] != 1000 or cell["status"] != {"200": 1000} for cell in cells)
        for cells in grouped.values()
    ):
        raise ValueError("Incomplete synthetic matrix")
    load = []
    for (delay, mode, clients), cells in grouped.items():
        load.append(
            {
                "delay_ms": delay,
                "mode": mode,
                "concurrency": clients,
                "n": sum(c["n"] for c in cells),
                "median_run_rps": median([c["rps"] for c in cells]),
                "median_run_latency_ms": {
                    key: median([c["latency_ms"][key] for c in cells])
                    for key in ("p50", "p95", "p99")
                },
                "max_rss_bytes": max(c["rss_bytes"] for c in cells),
            }
        )
    expected_faults = {
        "refused": (200, 100),
        "429": (429, 0),
        "401": (502, 0),
        "malformed": (502, 0),
        "slow_read": (504, 0),
        "exhausted": (503, 100),
    }
    if set(synthetic["faults"]) != expected_faults.keys():
        raise ValueError("Missing or unexpected fault workloads")
    for name, (status, alternates) in expected_faults.items():
        fault = synthetic["faults"][name]
        if (
            fault["status"] != {str(status): 100}
            or fault["attempts"].get("primary") != 100
            or fault["attempts"].get("alternate", 0) != alternates
        ):
            raise ValueError(f"Unexpected fault result for {name}")
    return {
        "source_sha256": {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in [*paths, log_path]
        },
        "startup_ms": live["startup_ms"],
        "live": live_stats,
        "auto_minus_direct_always_large": paired,
        "controlled_load": load,
        "faults": synthetic["faults"],
    }


if __name__ == "__main__":
    output = ARTIFACTS / "day8-review.json"
    output.write_text(json.dumps(review(), indent=2), encoding="utf-8")
    print(output)
