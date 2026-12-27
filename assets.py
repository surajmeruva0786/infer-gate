import argparse
import hashlib
import os
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(os.environ.get("INFERGATE_DATA", r"F:\infergate-data"))
ARC = "210d026faf9955653af8916fad021475a3f00453"
FILES = {}
for subset, hashes in {
    "Easy": [
        "b315db8a4be597dc7daa50a4e70d48dd7c990c32085629e6ccd8c926beaa80b5",
        "ed890ff1e4cef7a7140d3a30dcea3ed2c9d467c6458f447ad9ef0176d8dcbb74",
        "4160597d618ae851c7eb04e281574f3f654776216ac6b6641588d64527b47177",
    ],
    "Challenge": [
        "e488c1587ffdcfc8443f916c53488a95cd471c5790e0746c6bfe4cecf20962cb",
        "395a5c88d1580d69855fbaee9450270578df1ad5af6259771cd0a42c20e99f05",
        "62f03257e737aed263f55c6abf87c7bb0028a44a6bdd2a26eb1279eb42c1d1e9",
    ],
}.items():
    for split, h in zip(["train", "validation", "test"], hashes):
        FILES[f"{subset}-{split}.parquet"] = (
            f"https://huggingface.co/datasets/allenai/ai2_arc/resolve/{ARC}/ARC-{subset}/{split}-00000-of-00001.parquet",
            h,
        )
for s, rev, h in [
    (
        "0.5",
        "9217f5db79a29953eb74d5343926648285ec7e67",
        "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db",
    ),
    (
        "1.5",
        "91cad51170dc346986eccefdc2dd33a9da36ead9",
        "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e",
    ),
]:
    FILES[s + ".gguf"] = (
        f"https://huggingface.co/Qwen/Qwen2.5-{s}B-Instruct-GGUF/resolve/{rev}/qwen2.5-{s}b-instruct-q4_k_m.gguf",
        h,
    )
for name, h in [
    (
        "llama-b13418",
        "cf3b381c1ecfa6bbbc8b77b981eb7c2086aec6a9a7db4ed8962a9ec1e2be0e1b",
    ),
    (
        "cudart-llama",
        "8c79a9b226de4b3cacfd1f83d24f962d0773be79f1e7b75c6af4ded7e32ae1d6",
    ),
]:
    file = name + "-bin-win-cuda-12.4-x64.zip"
    FILES[file] = (
        "https://github.com/ggml-org/llama.cpp/releases/download/b13418/" + file,
        h,
    )


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def verify(fetch=False, *, runtime_only=False):
    for name, (url, h) in FILES.items():
        if runtime_only and name.endswith(".parquet"):
            continue
        path = ROOT / name
        if fetch and not path.exists():
            tmp = path.with_suffix(".part")
            subprocess.run(
                ["curl.exe", "-fsSL", "--retry", "3", "-o", tmp, url], check=True
            )
            if digest(tmp) != h:
                raise ValueError(name)
            tmp.replace(path)
        if digest(path) != h:
            raise ValueError(name)
        if fetch and name.endswith(".zip"):
            with zipfile.ZipFile(path) as archive:
                archive.extractall(ROOT / "b13418")
        print("verified", name, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--runtime-only",
        action="store_true",
        help="Fetch the pinned Windows runtime and GGUFs",
    )
    ROOT.mkdir(parents=True, exist_ok=True)
    verify(True, runtime_only=parser.parse_args().runtime_only)
