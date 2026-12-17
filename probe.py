"""CPU timing proxy only. No learned router or model selection."""

import hashlib
import subprocess
import time

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from arc import prepare
from assets import ROOT, digest

url = "https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/1110a243fdf4706b3f48f1d95db1a4f5529b4d41/"
for name in ("onnx/model.onnx", "tokenizer.json"):
    path = ROOT / name.split("/")[-1]
    if not path.exists():
        subprocess.run(
            ["curl.exe", "-fsSL", "--retry", "3", "-o", path, url + name], check=True
        )
    if name == "tokenizer.json":
        data = path.read_bytes()
        if (
            hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
            != "cb202bfe2e3c98645018a6d12f182a434c9d3e02"
        ):
            raise ValueError(name)
    elif (
        digest(path)
        != "6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452"
    ):
        raise ValueError(name)

opts = ort.SessionOptions()
opts.intra_op_num_threads = 4
model = ort.InferenceSession(
    str(ROOT / "model.onnx"), opts, providers=["CPUExecutionProvider"]
)
tok = Tokenizer.from_file(str(ROOT / "tokenizer.json"))
tok.no_padding()
tok.no_truncation()
pilot, _ = prepare()
times = []
for _, prompt, _, _ in pilot[:5] + pilot:
    start = time.perf_counter()
    ids = np.array([tok.encode(prompt).ids], dtype=np.int64)
    if ids.size > 256:
        raise ValueError("bypass")
    out = model.run(
        None,
        {
            "input_ids": ids,
            "attention_mask": np.ones_like(ids),
            "token_type_ids": np.zeros_like(ids),
        },
    )[0]
    vec = out.mean(axis=1)
    vec /= np.linalg.norm(vec)
    times.append(time.perf_counter() - start)
print("Mean ms", np.mean(times[5:]) * 1000)
(ROOT / "probe.json").write_text(__import__("json").dumps(times[5:]))
