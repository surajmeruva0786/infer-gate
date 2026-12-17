import json
import sqlite3
import statistics

from assets import ROOT, digest


def report(path):
    manifest = ROOT / "split.json"
    if json.loads(path.with_suffix(".json").read_text())["split"] != digest(manifest):
        raise ValueError("split mismatch")
    ids = json.loads(manifest.read_text())["pilot"]
    with sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True) as db:
        calls = {k: json.loads(v) for k, v in db.execute("select id,result from calls")}
    print(path.stem, "all records", len(calls))
    pilot_ids = set(ids)
    calls = {k: v for k, v in calls.items() if k.rsplit(":", 2)[0] in pilot_ids}
    rows = [[calls.get(f"{k}:0:{i}", {}) for i in range(2)] for k in ids]
    pairs = [(a, b) for a, b in rows if "correct" in a and "correct" in b]
    print("paired", len(pairs))
    for i in range(2):
        complete = [r[i] for r in rows if "correct" in r[i]]
        if not complete:
            continue
        times = [r["seconds"] for r in complete]
        print(
            i,
            "complete",
            len(times),
            "parsed",
            sum(r["letter"] is not None for r in complete),
            "correct",
            sum(r["correct"] for r in complete),
            "mean",
            statistics.mean(times),
            "median",
            statistics.median(times),
            "repeat identical",
            sum(
                calls.get(f"{k}:1:{i}", {}).get("output_hash", "")
                == calls.get(f"{k}:0:{i}", {}).get("output_hash")
                for k in ids[:20]
            ),
        )
    print(
        "small only, large only, both, neither",
        [
            sum((a["correct"], b["correct"]) == cell for a, b in pairs)
            for cell in [(1, 0), (0, 1), (1, 1), (0, 0)]
        ],
    )
    print(
        "retries",
        sum(x["attempt"] - 1 for x in calls.values()),
        "missing",
        sum(x["status"] == "missing" for x in calls.values()),
        "seconds",
        sum(x["seconds"] for x in calls.values()),
    )


if __name__ == "__main__":
    for path in ROOT.glob("*.sqlite"):
        report(path)
