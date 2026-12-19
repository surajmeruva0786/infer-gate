"""Development replay only. No policy freeze or held-out evaluation."""

import json
import time

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from threadpoolctl import threadpool_limits

from development import TAG, check, load
from features import CACHE, ROOT, Encoder, assemble, cache_key, digest


def gain(model, x):
    check(list(model.classes_) == [-1, 0, 1], "class order")
    p = model.predict_proba(x)
    return p[:, 2] - p[:, 0]


def replay(small, large, forced, score, budget):
    """Expected correct count under random tie breaking at the cutoff."""
    delta = large - small
    slots = budget - int(forced.sum())
    if slots < 0:
        raise ValueError("forced calls exceed budget")
    base = float(small.sum() + delta[forced].sum())
    if slots == 0:
        return base
    cut = np.sort(score[~forced])[-slots]
    above = (score > cut) & ~forced
    tied = (score == cut) & ~forced
    return float(base + delta[above].sum() + (slots - above.sum()) * delta[tied].mean())


def run():
    rows = load()
    with np.load(CACHE) as c:
        check(np.array_equal(c["keys"], [cache_key(r[1]) for r in rows]), "cache order")
        v, n, t, mu, sd = (c[k] for k in ("vectors", "lengths", "times", "mean", "std"))
    train = np.array([r[0].startswith("train/") for r in rows])
    valid = ~train
    fit = train & (n <= 256)
    np.testing.assert_allclose([mu, sd], [np.log(n[fit]).mean(), np.log(n[fit]).std()])
    np.testing.assert_allclose(np.linalg.norm(v[n <= 256], axis=1), 1, atol=1e-5)
    x = assemble(v, n, mu, sd)
    prompts = np.array([r[1] for r in rows])
    small, large = np.array([r[2:] for r in rows]).T
    y = large - small
    a, b = small[valid], large[valid]
    forced = n[valid] > 256
    budget = len(a) // 2
    result = {
        "config": TAG,
        "cache": digest(CACHE),
        "budget": budget,
        "bypasses": int(sum(n > 256)),
        "max_tokens": int(max(n)),
        "mean_encode_ms": float(t.mean() * 1000),
    }
    for name, mask in [("train", train), ("validation", valid)]:
        result[name] = [
            int(mask.sum()),
            int(small[mask].sum()),
            int(large[mask].sum()),
            *np.bincount(y[mask] + 1, minlength=3).tolist(),
        ]
    scores = {
        "random": np.zeros(len(a)),
        "short": -n[valid],
        "long": n[valid],
        "oracle": b - a,
    }
    tf = TfidfVectorizer()
    tf.fit(prompts[fit])
    models = {}
    for name, features in [
        ("tfidf", tf.transform(prompts)),
        ("minilm", v),
        ("minilm_length", x),
    ]:
        clf = LogisticRegression(C=1, max_iter=1000, random_state=17).fit(
            features[fit], y[fit]
        )
        scores[name] = gain(clf, features[valid])
        models[name] = clf
        result[name + "_tie_predictions"] = int(
            (clf.predict(features[valid]) == 0).sum()
        )
    result["correct"] = {k: replay(a, b, forced, s, budget) for k, s in scores.items()}
    enc = Encoder()
    timings = {k: [] for k in models}
    indices = np.flatnonzero(valid)
    for step, pos in enumerate(np.flatnonzero(~forced)[:205]):
        i = indices[pos]
        start = time.perf_counter()
        count, vec = enc.encode(prompts[i])
        single = assemble(vec[None, :], [count], mu, sd)
        encoded = time.perf_counter() - start
        check(count == n[i], "token count")
        np.testing.assert_allclose(single[0], x[i], atol=1e-6)
        for name, model in models.items():
            start = time.perf_counter()
            inp = (
                tf.transform([prompts[i]])
                if name == "tfidf"
                else single[:, :384]
                if name == "minilm"
                else single
            )
            pred = gain(model, inp)[0]
            elapsed = time.perf_counter() - start
            np.testing.assert_allclose(pred, scores[name][pos], atol=1e-6)
            if step >= 5:
                timings[name].append(
                    1000 * (elapsed + (0 if name == "tfidf" else encoded))
                )
    result["mean_ms"] = {k: float(np.mean(v)) for k, v in timings.items()}
    result["p95_ms"] = {k: float(np.percentile(v, 95)) for k, v in timings.items()}
    print(json.dumps(result, indent=2))
    (ROOT / "day2.json").write_text(json.dumps(result, indent=2))
    np.savez(ROOT / "day2-timing.npz", **timings)


if __name__ == "__main__":
    with threadpool_limits(limits=1, user_api="blas"):
        run()
