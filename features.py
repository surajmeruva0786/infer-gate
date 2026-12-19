import hashlib
import time

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from assets import ROOT, digest
from development import TAG, check, load

MODEL = "6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452"
TOKENIZER = "cb202bfe2e3c98645018a6d12f182a434c9d3e02"
REV = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
CACHE = ROOT / f"features-{TAG}.npz"


class Encoder:
    def __init__(self):
        check(digest(ROOT / "model.onnx") == MODEL, "encoder")
        path = ROOT / "tokenizer.json"
        b = path.read_bytes()
        check(
            hashlib.sha1(f"blob {len(b)}\0".encode() + b).hexdigest() == TOKENIZER,
            "tokenizer",
        )
        self.tok = Tokenizer.from_file(str(path))
        self.tok.no_padding()
        self.tok.no_truncation()
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 4
        self.session = ort.InferenceSession(
            str(ROOT / "model.onnx"), opts, providers=["CPUExecutionProvider"]
        )

    def encode(self, prompt):
        ids = np.array([self.tok.encode(prompt).ids], dtype=np.int64)
        if ids.size > 256:
            return ids.size, None
        output = self.session.run(
            None,
            {
                "input_ids": ids,
                "attention_mask": np.ones_like(ids),
                "token_type_ids": np.zeros_like(ids),
            },
        )[0]
        vector = output[0].mean(axis=0)
        return ids.size, vector / np.linalg.norm(vector)


def cache_key(prompt):
    return hashlib.sha256((REV + "\0" + prompt).encode()).hexdigest()


def assemble(vectors, lengths, mean, std):
    z = (np.log(lengths) - mean) / std
    return np.column_stack((vectors, z)).astype(np.float32)


def build():
    data = load()
    enc = Encoder()
    for row in data[:5]:
        enc.encode(row[1])
    vectors = np.zeros((len(data), 384), np.float32)
    lengths = []
    times = []
    for i, (_, prompt, *_) in enumerate(data):
        start = time.perf_counter()
        n, v = enc.encode(prompt)
        times.append(time.perf_counter() - start)
        lengths.append(n)
        if v is not None:
            vectors[i] = v
    train = np.array([k.startswith("train/") for k, *_ in data])
    lengths = np.array(lengths)
    logs = np.log(lengths[train & (lengths <= 256)])
    np.savez(
        CACHE,
        keys=[cache_key(r[1]) for r in data],
        vectors=vectors,
        lengths=lengths,
        times=times,
        mean=logs.mean(),
        std=logs.std(),
    )
    print(
        "max length",
        max(lengths),
        "bypasses",
        sum(lengths > 256),
        "mean ms",
        np.mean(times) * 1000,
        "sha",
        digest(CACHE),
    )


if __name__ == "__main__":
    build()
