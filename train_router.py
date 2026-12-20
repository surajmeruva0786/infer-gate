"""Train on development only and verify the candidate before freezing."""

import argparse
import hashlib
import json
import subprocess
import sys
import time

import numpy as np
import torch
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedShuffleSplit
from threadpoolctl import threadpool_limits
from torch import nn

from assets import ROOT, digest
from baselines import replay
from development import TAG, check, load
from features import CACHE, MODEL, REV, TOKENIZER, assemble, cache_key
from policy import BUNDLE, FREEZE, Router, choose, scores

SEEDS = (17, 29, 43)


def threshold_for(score, lengths, small, large):
    forced = lengths > 256
    budget = len(score) // 2
    check(forced.sum() <= budget, "Forced calls exceed budget")
    values = np.unique(score[~forced])
    cuts = np.r_[2.0, (values[:-1] + values[1:]) / 2, -2.0]
    best = (-1, 0, 0.0)
    for cut in cuts:
        route = choose(score, lengths, cut)
        calls = int(route.sum())
        if calls <= budget:
            best = max(
                best, (int(np.where(route, large, small).sum()), -calls, float(cut))
            )
    return {"correct": best[0], "calls": -best[1], "threshold": best[2]}


def neural(x, y, seed, fit, early):
    torch.manual_seed(seed)
    rng = torch.Generator().manual_seed(seed)
    inputs = torch.from_numpy(x)
    target = torch.from_numpy(y + 1)
    net = nn.Sequential(
        nn.Linear(x.shape[1], 64), nn.ReLU(), nn.Dropout(0.2), nn.Linear(64, 3)
    )
    optimizer = torch.optim.AdamW(net.parameters(), lr=0.001)
    loss_fn = nn.CrossEntropyLoss()
    best_loss = float("inf")
    history = []
    for epoch in range(30):
        net.train()
        for batch in np.array_split(
            fit[torch.randperm(len(fit), generator=rng).numpy()],
            np.arange(64, len(fit), 64),
        ):
            optimizer.zero_grad()
            loss_fn(net(inputs[batch]), target[batch]).backward()
            optimizer.step()
        net.eval()
        with torch.no_grad():
            inner_loss = float(loss_fn(net(inputs[early]), target[early]))
            train_loss = float(loss_fn(net(inputs[fit]), target[fit]))
        history.append(
            {"epoch": epoch + 1, "train_loss": train_loss, "inner_loss": inner_loss}
        )
        if inner_loss < best_loss:
            best_loss = inner_loss
            best_epoch = epoch
            weights = [net[i].weight.detach().tolist() for i in (0, 3)]
            biases = [net[i].bias.detach().tolist() for i in (0, 3)]
        elif epoch - best_epoch >= 4:
            break
    return (
        {"width": x.shape[1], "weights": weights, "biases": biases},
        history,
        best_epoch + 1,
    )


def inputs():
    rows = load()
    day2 = json.loads((ROOT / "day2.json").read_text())
    check(
        day2["config"] == TAG and digest(CACHE) == day2["cache"], "Day 2 cache digest"
    )
    prompts = np.array([r[1] for r in rows])
    with np.load(CACHE, allow_pickle=False) as cache:
        check(
            np.array_equal(cache["keys"], [cache_key(p) for p in prompts]), "cache keys"
        )
        v, n, mean, std = (cache[k] for k in ("vectors", "lengths", "mean", "std"))
    train = np.array([r[0].startswith("train/") for r in rows])
    valid = np.array([r[0].startswith("validation/") for r in rows])
    check(np.all(train ^ valid), "development splits")
    small, large = np.array([r[2:] for r in rows]).T
    return (
        rows,
        prompts,
        n,
        v,
        float(mean),
        float(std),
        train,
        valid,
        small,
        large,
        day2,
    )


def decisions_digest(mask):
    return hashlib.sha256(mask.astype(np.uint8).tobytes()).hexdigest()


def parity():
    bundle = json.loads(BUNDLE.read_text())
    _, prompts, n, _, _, _, _, valid, small, large, _ = inputs()
    router = Router(bundle)
    pred = np.array([router.route(p) for p in prompts[valid]])
    check(
        decisions_digest(pred) == bundle["validation_decisions"],
        "fresh prompt decisions differ",
    )
    check(int(pred.sum()) == bundle["validation"]["calls"], "large calls differ")
    check(
        int(np.where(pred, large[valid], small[valid]).sum())
        == bundle["validation"]["correct"],
        "accuracy differs",
    )
    check(len(pred) == len(n[valid]), "validation coverage")
    print(f"Fresh process reproduced all {len(pred)} validation decisions", flush=True)


def run():
    check(not FREEZE.exists(), "Existing freeze. Use --verify to check it.")
    start = time.perf_counter()
    rows, prompts, n, v, mean, std, train, valid, small, large, day2 = inputs()
    y = large - small
    x = assemble(v, n, mean, std)
    fit = np.flatnonzero(train & (n <= 256))
    outer_ids = np.flatnonzero(valid)
    nv, a, b = n[valid], small[valid], large[valid]
    # The duplicate audit left one retained row per training stem group.
    inner_a, inner_b = next(
        StratifiedShuffleSplit(n_splits=1, test_size=0.15, random_state=17).split(
            fit, y[fit]
        )
    )
    inner_fit, early = fit[inner_a], fit[inner_b]
    tf = TfidfVectorizer().fit(prompts[fit])
    sparse = tf.transform(prompts)
    report = {
        "seeds": SEEDS,
        "inner_fit": len(inner_fit),
        "inner_early": len(early),
        "inner_ids": [rows[i][0] for i in early],
        "candidates": {},
    }
    candidates = []

    def evaluate(name, model, features, encoder_ms, extra=None, deploy=True, **detail):
        packed = {
            k: [np.asarray(layer) for layer in value] if k != "width" else value
            for k, value in model.items()
        }
        score = scores(packed, features[valid])
        samples = []
        for i in outer_ids[:205]:
            tick = time.perf_counter()
            scores(packed, features[i : i + 1])
            samples.append((time.perf_counter() - tick) * 1000)
        timing = encoder_ms + float(np.mean(samples[5:]))
        result = threshold_for(score, nv, a, b)
        report["candidates"][name] = {**result, "routing_estimate_ms": timing, **detail}
        if deploy:
            candidates.append((name, model, score, result, timing, extra or {}))
        print(name, result, flush=True)

    for name, features in [("tfidf", sparse), ("minilm", v), ("minilm_length", x)]:
        clf = LogisticRegression(C=1, max_iter=1000, random_state=17).fit(
            features[fit], y[fit]
        )
        extra = (
            {
                "vocabulary": {k: int(i) for k, i in tf.vocabulary_.items()},
                "idf": tf.idf_.tolist(),
            }
            if name == "tfidf"
            else None
        )
        evaluate(
            name,
            {
                "width": features.shape[1],
                "weights": [clf.coef_.tolist()],
                "biases": [clf.intercept_.tolist()],
            },
            features,
            day2["mean_ms"][name],
            extra,
        )

    BUNDLE.parent.mkdir(parents=True, exist_ok=True)
    for name, features in [("mlp", v), ("mlp_length", x)]:
        for seed in SEEDS:
            model, history, epoch = neural(features, y, seed, inner_fit, early)
            label = f"{name}_{seed}"
            evaluate(
                label,
                model,
                features,
                day2["mean_encode_ms"],
                deploy=seed == SEEDS[0],
                curves=history,
                best_epoch=epoch,
            )
            if seed == SEEDS[0]:
                (BUNDLE.parent / f"{label}.json").write_text(
                    json.dumps(model), encoding="utf-8"
                )

    name, model, score, result, _, extra = max(
        candidates, key=lambda c: (c[3]["correct"], -c[4], -len(c[1]["weights"]))
    )
    forced = nv > 256
    budget = len(nv) // 2
    simple = {
        k: replay(a, b, forced, s, budget)
        for k, s in {
            "random": np.zeros(len(nv)),
            "longest": nv,
            "shortest": -nv,
        }.items()
    }
    comparator = max(simple, key=simple.get)
    report.update(simple_at_budget=simple, selected=name, comparator=comparator)
    bundle = {
        "name": name,
        "model": model,
        "mean": mean,
        "std": std,
        **extra,
        "encoder_revision": REV,
        "threshold": result["threshold"],
        "validation": result,
        "validation_decisions": decisions_digest(
            choose(score, nv, result["threshold"])
        ),
    }
    BUNDLE.write_text(json.dumps(bundle), encoding="utf-8")
    report_path = BUNDLE.with_name("validation.json")
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    subprocess.run([sys.executable, __file__, "--verify-candidate"], check=True)
    neural_files = {p.name: digest(p) for p in BUNDLE.parent.glob("mlp*_17.json")}
    manifest = {
        "policy": digest(BUNDLE),
        "validation": digest(report_path),
        "neural_checkpoints": neural_files,
        "split": digest(ROOT / "split.json"),
        "cache": digest(CACHE),
        "collection": TAG,
        "encoder": MODEL,
        "tokenizer": TOKENIZER,
        "comparator": comparator,
        "validation_budget_fraction": 0.5,
        "max_accuracy_loss_points": 2,
        "bootstrap": {
            "resamples": 2000,
            "seed": 17,
            "unit": "question group",
            "stratify": "subset",
        },
        "decision_rule": {
            "matched_share_gain_lower_95_gt": 0,
            "loss_upper_95_lte_points": 2,
            "mean_latency_must_improve": True,
        },
    }
    FREEZE.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(
        "Frozen",
        name,
        comparator,
        digest(FREEZE),
        "seconds",
        round(time.perf_counter() - start, 1),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--verify-candidate", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(2)
    with threadpool_limits(limits=1, user_api="blas"):
        if args.verify:
            from policy import load_frozen

            load_frozen()
        if args.verify or args.verify_candidate:
            parity()
        else:
            run()
