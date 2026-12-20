import pytest

pytest.importorskip("torch")
pytest.importorskip("sklearn")
pytest.importorskip("onnxruntime")

import numpy as np

from policy import choose, scores
from train_router import threshold_for


def test_threshold_respects_ties_and_forced_calls():
    score = np.array([0.9, 0.6, 0.6, 0.1])
    lengths = np.array([257, 50, 50, 50])
    small = np.zeros(4, dtype=int)
    large = np.ones(4, dtype=int)
    result = threshold_for(score, lengths, small, large)
    assert result["calls"] == result["correct"] == 1
    np.testing.assert_array_equal(
        choose(score, lengths, result["threshold"]), [True, False, False, False]
    )


def test_gain_sign_and_feature_width():
    model = {"width": 1, "weights": [[[-1], [0], [1]]], "biases": [[0, 0, 0]]}
    gain = scores(model, np.array([[-1, 10000], [0, 10000], [1, -10000]]))
    assert gain[0] < 0 == gain[1] < gain[2]
