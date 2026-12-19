import pytest

pytest.importorskip("sklearn")
pytest.importorskip("onnxruntime")
import numpy as np

from baselines import replay
from features import Encoder, assemble, cache_key


def test_matched_share_and_ties():
    a = np.array([1, 0, 0])
    b = np.array([0, 1, 1])
    f = np.zeros(3, bool)
    assert replay(a, b, f, b - a, 2) == 3
    assert replay(a, b, f, np.zeros(3), 1) == pytest.approx(4 / 3)
    f[0] = True
    assert replay(a, b, f, b - a, 1) == 0
    with pytest.raises(ValueError):
        replay(a, b, f, b - a, 0)


def test_scaling_parity():
    v = np.eye(2)
    x = assemble(v, [2, 4], np.log(2), np.log(2))
    np.testing.assert_array_equal(x[:, 2], [0, 1])
    np.testing.assert_array_equal(x[1:], assemble(v[1:], [4], np.log(2), np.log(2)))
    assert cache_key("a") != cache_key("b")


def test_bypass_before_inference():
    from types import SimpleNamespace

    encoder = Encoder.__new__(Encoder)
    encoder.tok = SimpleNamespace(
        encode=lambda _: SimpleNamespace(ids=list(range(257)))
    )
    assert encoder.encode("long") == (257, None)
