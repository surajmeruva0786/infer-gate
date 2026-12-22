import numpy as np
import pytest

pytest.importorskip("sklearn")
pytest.importorskip("onnxruntime")

from evaluate_held_out import interval, ranked_calls


def test_matched_budget_preserves_forced_calls_and_stable_ties():
    order = np.array(["d", "c", "a", "b"])
    selected = ranked_calls(
        np.array([4, 4, 4, 1]), np.array([True, False, False, False]), 2, order
    )
    assert selected.tolist() == [True, False, True, False]


def test_paired_stratification_preserves_fixed_subset_sizes():
    values = np.array([[1], [1], [-1]])
    strata = [np.array([True, True, False]), np.array([False, False, True])]
    np.testing.assert_allclose(
        interval(values, strata, {"seed": 17, "resamples": 20}), [[1 / 3, 1 / 3]]
    )
