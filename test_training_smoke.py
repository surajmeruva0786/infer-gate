import json

import numpy as np
import pytest

torch = pytest.importorskip("torch")
pytest.importorskip("sklearn")
pytest.importorskip("onnxruntime")

from policy import choose, scores
from train_router import neural


def test_tiny_cpu_training_and_json_artifact_parity(tmp_path):
    torch.set_num_threads(1)
    samples = np.random.default_rng(17).normal(size=(36, 385)).astype(np.float32)
    target = np.resize(np.array([-1, 0, 1]), len(samples))
    model, curves, epoch = neural(samples, target, 17, np.arange(24), np.arange(24, 30))
    assert curves and 1 <= epoch <= len(curves)
    artifact = tmp_path / "policy.json"
    artifact.write_text(json.dumps(model), encoding="utf-8")
    loaded = json.loads(artifact.read_text(encoding="utf-8"))
    cached = scores(model, samples[30:])
    online = np.array([scores(loaded, row[None, :])[0] for row in samples[30:]])
    np.testing.assert_allclose(cached, online, atol=1e-8)
    np.testing.assert_array_equal(
        choose(cached, np.arange(6), 0.224), choose(online, np.arange(6), 0.224)
    )
