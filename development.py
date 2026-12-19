"""Verify the corrected run and reconstruct development inputs in manifest order."""

import json
import sqlite3
import unicodedata
from collections import defaultdict
from pathlib import Path

import pyarrow.parquet as pq

from arc import render
from assets import FILES, ROOT, digest

TAG = "81dcb7928e622e9a1a7ebe70797729ab834890a17e8653b2d233ae7000f1106a"


def check(ok, what):
    if not ok:
        raise ValueError(what)


def normalize(text):
    return " ".join(unicodedata.normalize("NFKC", text).casefold().split())


def audit(manifest):
    items = {}
    answers = {}
    index = defaultdict(list)
    skipped = {x: (reason, y) for x, reason, y in manifest["removed"]}
    conflicts = []
    reviewed = 0
    for split in ["test", "validation", "train"]:
        for subset in ["Easy", "Challenge"]:
            file = ROOT / f"{subset}-{split}.parquet"
            check(digest(file) == FILES[file.name][1], file.name)
            cols = ["id", "question"] if split == "test" else None
            for row in pq.read_table(file, columns=cols).to_pylist():
                key = f"{split}/{subset}/{row['id']}"
                stem = normalize(row["question"])
                w = stem.split()
                s = set(zip(w, w[1:], w[2:])) or {tuple(w)}
                prior = {k: (other, t) for token in s for k, other, t in index[token]}
                matches = {
                    k: "exact" if stem == other else "near"
                    for k, (other, t) in prior.items()
                    if len(s & t) >= 0.85 * len(s | t)
                }
                for token in s:
                    index[token].append((key, stem, s))
                if split != "test":
                    item = render(row)
                    answers[key] = normalize(row["choices"]["text"][ord(item[2]) - 65])
                if key in skipped:
                    reason, y = skipped[key]
                    check(matches.get(y) == reason, key)
                    if key in answers and y in answers:
                        reviewed += 1
                        if answers[key] != answers[y]:
                            conflicts.append([key, y])
                else:
                    check(not matches, key)
                    if split != "test":
                        items[key] = item
    check(list(items) == manifest["dev"] and len(items) == 4211, "development mismatch")
    print(
        "development duplicate comparisons",
        reviewed,
        "different answer texts",
        conflicts,
    )
    return items


def load():
    config = ROOT / f"{TAG}.json"
    check(digest(config) == TAG, "configuration")
    meta = json.loads(config.read_text())
    check(meta["renderer"] == digest(Path(__file__).with_name("arc.py")), "renderer")
    path = ROOT / "split.json"
    check(digest(path) == meta["split"], "manifest")
    manifest = json.loads(path.read_text())
    items = audit(manifest)
    uri = (ROOT / f"{TAG}.sqlite").as_uri()
    with sqlite3.connect(uri + "?mode=ro", uri=True) as db:
        check(db.execute("pragma integrity_check").fetchone() == ("ok",), "database")
        rows = {k: json.loads(v) for k, v in db.execute("select id,result from calls")}
    check(len(rows) == 8462, "unexpected rows")
    results = []
    for k, (prompt, letters, answer) in items.items():
        pair = []
        for i in range(2):
            r = rows[f"{k}:0:{i}"]
            check(
                r["status"] == "ok"
                and r["letter"] in list(letters)
                and r["correct"] == (answer == r["letter"]),
                k,
            )
            if k in manifest["pilot"][:20]:
                check(rows[f"{k}:1:{i}"]["output_hash"] == r["output_hash"], "repeat")
            pair.append(int(r["correct"]))
        results.append((k, prompt, *pair))
    return results


if __name__ == "__main__":
    load()
