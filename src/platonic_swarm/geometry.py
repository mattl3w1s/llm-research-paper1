"""Fit on calibration examples only; evaluate on disjoint held-out examples."""
from dataclasses import dataclass

import numpy as np


@dataclass
class Alignment:
    source_mean: np.ndarray
    target_mean: np.ndarray
    rotation: np.ndarray
    scale: float

    def transform(self, x):
        return (x - self.source_mean) @ self.rotation * self.scale + self.target_mean


def fit_alignment(x, y):
    """Row-major paired examples; rectangular partial isometry if widths differ."""
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    if x.ndim != 2 or y.ndim != 2 or len(x) != len(y) or len(x) < 2:
        raise ValueError("Need paired 2D arrays with at least two examples")
    mx, my = x.mean(0), y.mean(0)
    a, b = x - mx, y - my
    u, _, vt = np.linalg.svd(a.T @ b, full_matrices=False)
    r = u @ vt
    ar = a @ r
    denom = np.sum(ar**2)
    if denom <= 0:
        raise ValueError("Degenerate calibration activations")
    return Alignment(mx, my, r, float(np.sum(ar * b) / denom))


def subspace_overlap(q, r):
    """Inputs are orthonormal column bases, not raw activations."""
    if q.shape[0] != r.shape[0] or min(q.shape[1], r.shape[1]) == 0:
        raise ValueError("Require nonempty bases in the same ambient space")
    return float(np.linalg.norm(q.T @ r, 'fro') ** 2 / min(q.shape[1], r.shape[1]))
