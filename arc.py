import json
import random
import re
import unicodedata
from collections import defaultdict
from string import ascii_uppercase

import pyarrow.parquet as pq

from assets import ROOT


def render(row):
    labels = row["choices"]["label"]
    texts = row["choices"]["text"]
    if not (
        2 <= len(labels) == len(texts) == len(set(labels)) <= 26
        and all(x and x.strip() for x in labels + texts)
        and row["answerKey"] in labels
        and row["question"].strip()
    ):
        raise ValueError("invalid ARC item")
    letters = ascii_uppercase[: len(labels)]
    options = "\n".join(f"{a}. {b}" for a, b in zip(letters, texts))
    return (
        f"{row['question']}\n{options}\nAnswer with only the letter of the correct choice.",
        letters,
        letters[labels.index(row["answerKey"])],
    )


def parse(text, letters):
    m = re.fullmatch(r"\s*([A-Z])[.!?]?\s*", text)
    return m[1] if m and m[1] in letters else None


def prepare():
    seen = {}
    postings = defaultdict(list)
    removed = []
    kept = defaultdict(list)
    for split in ["test", "validation", "train"]:
        for subset in ["Easy", "Challenge"]:
            cols = ["id", "question"] if split == "test" else None
            for row in pq.read_table(
                ROOT / f"{subset}-{split}.parquet", columns=cols
            ).to_pylist():
                key = f"{split}/{subset}/{row['id']}"
                stem = " ".join(
                    unicodedata.normalize("NFKC", row["question"]).casefold().split()
                )
                words = stem.split()
                shingles = set(zip(words, words[1:], words[2:])) or {tuple(words)}
                match = seen.get(stem)
                reason = "exact"
                if not match:
                    candidates = {k: s for t in shingles for k, s in postings[t]}
                    for k, s in sorted(candidates.items()):
                        if len(s & shingles) / len(s | shingles) >= 0.85:
                            match = k
                            reason = "near"
                            break
                seen.setdefault(stem, key)
                for t in shingles:
                    postings[t].append((key, shingles))
                if match:
                    removed.append((key, reason, match))
                    continue
                if split == "test":
                    continue
                try:
                    item = render(row)
                except ValueError:
                    removed.append((key, "invalid", None))
                    continue
                kept[split, subset].append((key, *item))
    rng = random.Random(17)
    pilot = []
    for subset in ["Easy", "Challenge"]:
        pilot.extend(rng.sample(kept["train", subset], 100))
    rng.shuffle(pilot)
    dev = [v for values in kept.values() for v in values]
    manifest = {
        "removed": removed,
        "pilot": [x[0] for x in pilot],
        "dev": [x[0] for x in dev],
    }
    (ROOT / "split.json").write_text(json.dumps(manifest, indent=2))
    print("removed", len(removed), "dev", len(dev))
    return pilot, dev


if __name__ == "__main__":
    prepare()
