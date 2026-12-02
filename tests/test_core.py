import numpy as np

from platonic_swarm.behavior import coverage, rasch_residuals
from platonic_swarm.geometry import fit_alignment, subspace_overlap


def test_alignment():
    rng = np.random.default_rng(7)
    x = rng.normal(size=(100, 8))
    q, _ = np.linalg.qr(rng.normal(size=(8, 8)))
    y = 2 * x @ q + 5
    fit = fit_alignment(x[:70], y[:70])
    np.testing.assert_allclose(fit.transform(x[70:]), y[70:], atol=1e-10)


def test_overlap():
    q = np.eye(4)[:, :2]
    assert subspace_overlap(q, q) == 1 or np.isclose(subspace_overlap(q, q), 1)
    assert subspace_overlap(q, np.eye(4)[:, 2:]) == 0


def test_behavior():
    y = [[1, 1, 0, 0], [0, 0, 1, 1]]
    assert coverage(y)['oracle'] == 1
    assert rasch_residuals(y).shape == (2, 4)
