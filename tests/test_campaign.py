import numpy as np

from platonic_swarm.campaign import score


def test_known_transform_beats_shuffle():
    rng = np.random.default_rng(5)
    x = rng.normal(size=(100, 8))
    q, _ = np.linalg.qr(rng.normal(size=(8, 8)))
    y = x @ q * 2 + 4
    result = score(x, y, np.arange(75), np.arange(75, 100))
    assert result["nmse"] < 1e-20
    assert result["shuffled_nmse"] > 0.1
    assert result["cosine"] > .999
