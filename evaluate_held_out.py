"""Replay the frozen policy. Write aggregate metrics and a private smoke fixture."""

import hashlib
import json
import sqlite3
from collections import Counter

import numpy as np
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    log_loss,
    roc_auc_score,
)

from assets import FILES, ROOT, digest
from collect import held_out_items
from features import Encoder, assemble
from policy import BUNDLE, FREEZE, choose, load_frozen, scores

REPORT = FREEZE.with_name("held-out-report.json")
FIXTURE = FREEZE.with_name("held-out-parity.json")


def ranked_calls(score, forced, budget, tie_keys):
    eligible = np.flatnonzero(~forced)
    remaining = budget - int(forced.sum())
    if not 0 <= remaining <= len(eligible):
        raise ValueError("Call budget is incompatible with forced routes")
    ranking = np.lexsort((tie_keys[eligible], -score[eligible]))
    selected = forced.copy()
    selected[eligible[ranking[:remaining]]] = True
    return selected


def load_outcomes(items, path):
    expected = {f"{key}:0:{candidate}" for key, *_ in items for candidate in (0, 1)}
    with sqlite3.connect(path.as_uri() + "?mode=ro", uri=True) as db:
        if db.execute("pragma integrity_check").fetchone() != ("ok",):
            raise ValueError("Held-out database failed integrity check")
        calls = {
            key: json.loads(value)
            for key, value in db.execute("SELECT id,result FROM calls")
        }
    if not calls.keys() <= expected:
        raise ValueError("Unexpected rows in held-out database")
    pairs, omitted = [], Counter()
    for key, prompt, letters, answer in items:
        pair = [calls.get(f"{key}:0:{i}", {}) for i in (0, 1)]
        if not all(row.get("status") == "ok" for row in pair):
            omitted[key.split("/")[1]] += 1
            continue
        for row in pair:
            letter = row["letter"]
            if (letter is not None and letter not in letters) or row["correct"] != (
                letter == answer
            ):
                raise ValueError(f"Stored scoring mismatch for {key}")
        pairs.append((key, prompt, int(pair[0]["correct"]), int(pair[1]["correct"])))
    if sum(omitted.values()):
        raise ValueError(
            f"Resume held-out collection before replay. Incomplete pairs by subset {dict(omitted)}"
        )
    return pairs


def interval(values, strata, config):
    """Paired percentile bootstrap, stratified by subset over retained stem groups."""
    rng = np.random.default_rng(config["seed"])
    draws = np.zeros((config["resamples"], values.shape[1]))
    for mask in strata:
        subset = values[mask]
        for i in range(len(draws)):
            draws[i] += subset[rng.integers(len(subset), size=len(subset))].sum(axis=0)
    return np.quantile(draws / len(values), [0.025, 0.975], axis=0).T.tolist()


def evaluation():
    bundle, manifest = load_frozen()
    if manifest["comparator"] != "longest" or bundle["name"] != "minilm_length":
        raise ValueError("Unexpected frozen policy or comparator")
    freeze_hash = digest(FREEZE)
    if digest(BUNDLE.with_name("validation.json")) != manifest["validation"]:
        raise ValueError("Validation report digest mismatch")
    config = ROOT / (manifest["collection"] + ".json")
    if digest(config) != manifest["collection"]:
        raise ValueError("Collection manifest digest mismatch")
    for subset in ("Easy", "Challenge"):
        name = f"{subset}-test.parquet"
        if digest(ROOT / name) != FILES[name][1]:
            raise ValueError(f"Pinned test dataset digest mismatch for {subset}")
    database = FREEZE.parent / f"held-out-{freeze_hash}.sqlite"
    records = load_outcomes(list(held_out_items()), database)
    keys = [r[0] for r in records]
    subsets = np.array([key.split("/")[1] for key in keys])
    a, b = np.array([r[2:] for r in records]).T
    delta = b - a
    enc = Encoder()
    lengths = []
    vectors = []
    for _, prompt, *_ in records:
        n, vector = enc.encode(prompt)
        lengths.append(n)
        vectors.append(
            vector if vector is not None else np.zeros(384, dtype=np.float32)
        )
    lengths = np.array(lengths)
    features = assemble(np.array(vectors), lengths, bundle["mean"], bundle["std"])
    gain = scores(bundle["model"], features)
    forced = lengths > 256
    learned = choose(gain, lengths, bundle["threshold"])
    budget = int(learned.sum())
    order = np.array(
        [hashlib.sha256(("17:" + key).encode()).hexdigest() for key in keys]
    )
    longest = ranked_calls(lengths, forced, budget, order)
    oracle = ranked_calls(delta, forced, budget, order)
    random_probability = (budget - forced.sum()) / max(1, (~forced).sum())
    accuracies = {
        "frozen": np.where(learned, b, a),
        "longest": np.where(longest, b, a),
        "random_expected": a + np.where(forced, 1, random_probability) * delta,
        "always_small": a,
        "always_large": b,
        "oracle": np.where(oracle, b, a),
    }
    strata = [subsets == name for name in ("Easy", "Challenge")]
    aggs = {name: float(v.mean()) for name, v in accuracies.items()}
    differences = {
        "gain_vs_longest": accuracies["frozen"] - accuracies["longest"],
        "loss_vs_always_large": b - accuracies["frozen"],
        "regret_to_oracle": accuracies["oracle"] - accuracies["frozen"],
    }
    ci = interval(
        np.column_stack(list(differences.values())), strata, manifest["bootstrap"]
    )
    lengths_bands = [(1, 64), (65, 128), (129, 256), (257, np.inf)]
    slicing = {
        name: {
            "pairs": int(mask.sum()),
            "large_calls": int(learned[mask].sum()),
            "accuracy": {
                method: float(value[mask].mean())
                for method, value in accuracies.items()
            },
        }
        for name, mask in [
            *zip(("Easy", "Challenge"), strata),
            *(
                (f"{low}-{high}", (lengths >= low) & (lengths <= high))
                for low, high in lengths_bands
            ),
        ]
        if mask.any()
    }
    retrospective = []
    for share in (0, 0.25, 0.5, 0.75, 1):
        calls = int(share * len(records))
        if forced.sum() > calls:
            continue
        retrospective.append(
            {
                "calls": calls,
                "share": calls / len(records),
                **{
                    method: float(
                        np.where(ranked_calls(score, forced, calls, order), b, a).mean()
                    )
                    for method, score in (
                        ("learned_ranking", gain),
                        ("longest", lengths),
                        ("oracle", delta),
                    )
                },
            }
        )
    report = {
        "freeze": freeze_hash,
        "policy": digest(BUNDLE),
        "database": digest(database),
        "threshold": bundle["threshold"],
        "pairs": len(records),
        "missing_pairs": 0,
        "coverage": float((~forced).mean()),
        "forced_large": int(forced.sum()),
        "large_calls": budget,
        "large_share": float(learned.mean()),
        "accuracy": aggs,
        "slices": slicing,
        "macro_accuracy": {
            name: float(np.mean([value[mask].mean() for mask in strata]))
            for name, value in accuracies.items()
        },
        "cells": {
            "both_correct": int(((a == 1) & (b == 1)).sum()),
            "neither_correct": int(((a == 0) & (b == 0)).sum()),
            "small_only": int((delta == -1).sum()),
            "large_only": int((delta == 1).sum()),
        },
        "directional_errors": {
            "missed_gains": int(((delta == 1) & ~learned).sum()),
            "small_calls": int((~learned).sum()),
            "harmful_escalations": int(((delta == -1) & learned).sum()),
            "large_calls": budget,
        },
        "paired": {
            name: {"difference": float(values.mean()), "ci95": bounds}
            for (name, values), bounds in zip(differences.items(), ci)
        },
        "retrospective": retrospective,
    }
    active = ~forced
    model = bundle["model"]
    logits = features[active] @ np.asarray(model["weights"][0]).T + model["biases"][0]
    exp = np.exp(logits - logits.max(axis=1, keepdims=True))
    prob = exp / exp.sum(axis=1, keepdims=True)
    target = delta[active] + 1
    bins = np.minimum((prob[:, 2] * 10).astype(int), 9)
    report["prediction"] = {
        "label_order": ["loss", "tie", "win"],
        "confusion": confusion_matrix(
            target, prob.argmax(axis=1), labels=[0, 1, 2]
        ).tolist(),
        "macro_f1": float(f1_score(target, prob.argmax(axis=1), average="macro")),
        "log_loss": float(log_loss(target, prob, labels=[0, 1, 2])),
        "multiclass_brier": float(
            np.mean(np.sum((prob - np.eye(3)[target]) ** 2, axis=1))
        ),
        "win_auc": float(roc_auc_score(target == 2, prob[:, 2])),
        "win_average_precision": float(
            average_precision_score(target == 2, prob[:, 2])
        ),
        "win_reliability": [
            {
                "bin": i,
                "count": int((bins == i).sum()),
                "mean_predicted": float(prob[bins == i, 2].mean()),
                "mean_observed": float((target[bins == i] == 2).mean()),
            }
            for i in range(10)
            if (bins == i).any()
        ],
    }
    fixtures = []
    for mask in strata:
        for large in (False, True):
            for i in np.flatnonzero(mask & (learned == large))[:2]:
                fixtures.append({"id": keys[i], "large": large})
    FIXTURE.write_text(
        json.dumps({"freeze": freeze_hash, "items": fixtures}, indent=2),
        encoding="utf-8",
    )
    REPORT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    result = evaluation()
    print(
        json.dumps(
            {
                k: result[k]
                for k in (
                    "pairs",
                    "large_calls",
                    "accuracy",
                    "paired",
                    "directional_errors",
                )
            },
            indent=2,
        )
    )
