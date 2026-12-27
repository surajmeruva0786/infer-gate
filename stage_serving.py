"""Stage only the frozen serving artifacts for the read-only container mount."""

import argparse
import shutil
from pathlib import Path

from assets import ROOT, digest
from features import Encoder
from policy import BUNDLE, FREEZE, load_frozen


def stage(destination):
    _, freeze = load_frozen()
    Encoder()  # Validate the pinned ONNX and tokenizer before copying.
    config = ROOT / (freeze["collection"] + ".json")
    if digest(config) != freeze["collection"]:
        raise ValueError("Collection configuration digest mismatch")
    sources = (
        BUNDLE,
        FREEZE,
        config,
        ROOT / "split.json",
        ROOT / "model.onnx",
        ROOT / "tokenizer.json",
    )
    allowed = {source.relative_to(ROOT) for source in sources}
    allowed_dirs = {p.parent for p in allowed}
    for existing in destination.rglob("*"):
        expected = allowed_dirs if existing.is_dir() else allowed
        if existing.is_symlink() or existing.relative_to(destination) not in expected:
            raise ValueError("Use a dedicated serving directory without extra files")
    for source in sources:
        target = destination / source.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    print(destination.resolve())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("destination", type=Path)
    stage(parser.parse_args().destination)
