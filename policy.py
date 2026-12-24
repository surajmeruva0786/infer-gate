"""Frozen routing decisions shared by validation replay and serving."""

import json

import numpy as np

from assets import ROOT, digest
from features import Encoder, assemble

BUNDLE = ROOT / "day3" / "policy.json"
FREEZE = BUNDLE.with_name("freeze.json")


def scores(model, features):
    inputs = features[:, : model["width"]]
    for i, (weights, bias) in enumerate(zip(model["weights"], model["biases"])):
        inputs = np.asarray(inputs @ np.asarray(weights).T) + bias
        if i + 1 < len(model["weights"]):
            inputs = np.maximum(inputs, 0)
    odds = np.exp(inputs - inputs.max(axis=1, keepdims=True))
    return (odds[:, 2] - odds[:, 0]) / odds.sum(axis=1)


def choose(score, lengths, threshold):
    return (lengths > 256) | (score >= threshold)


def load_frozen():
    manifest = json.loads(FREEZE.read_text())
    if (
        digest(BUNDLE) != manifest["policy"]
        or digest(ROOT / "split.json") != manifest["split"]
    ):
        raise ValueError("Frozen policy or split digest mismatch")
    return json.loads(BUNDLE.read_text()), manifest


class Router:
    def __init__(self, bundle):
        self.bundle = bundle
        self.encoder = Encoder()
        self.vectorizer = None
        if "vocabulary" in bundle:
            from sklearn.feature_extraction.text import TfidfVectorizer

            self.vectorizer = TfidfVectorizer(vocabulary=bundle["vocabulary"])
            self.vectorizer.idf_ = np.asarray(bundle["idf"])

    def route(self, prompt):
        return self.decision(prompt)[0]

    def decision(self, prompt):
        length, vector = self.encoder.encode(prompt)
        if vector is None:
            return True, None
        features = (
            self.vectorizer.transform([prompt])
            if self.vectorizer is not None
            else assemble(
                vector[None], [length], self.bundle["mean"], self.bundle["std"]
            )
        )
        score = scores(self.bundle["model"], features)
        return bool(
            choose(score, np.array([length]), self.bundle["threshold"])[0]
        ), float(score[0])
