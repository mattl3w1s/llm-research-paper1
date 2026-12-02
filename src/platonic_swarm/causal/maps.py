"""Centered scaled semi-orthogonal maps with Plato's Key Frobenius scale."""
from dataclasses import dataclass

import numpy as np

from platonic_swarm.geometry import Alignment


@dataclass
class AlignmentDiagnostics:
    singular_values: list
    rank: int
    source_frobenius: float
    target_frobenius: float
    scale: float
    source_dim: int
    target_dim: int


def fit_frobenius_alignment(x, y):
    """Row-major paired examples; scale = ||Y_c||_F / ||X_c||_F (Plato's Key)."""
    x, y = np.asarray(x, dtype=np.float64), np.asarray(y, dtype=np.float64)
    if x.ndim != 2 or y.ndim != 2 or len(x) != len(y) or len(x) < 2:
        raise ValueError("Need paired 2D arrays with at least two examples")
    mx, my = x.mean(0), y.mean(0)
    a, b = x - mx, y - my
    u, svals, vt = np.linalg.svd(a.T @ b, full_matrices=False)
    rotation = u @ vt
    src_f = float(np.linalg.norm(a, "fro"))
    tgt_f = float(np.linalg.norm(b, "fro"))
    if src_f <= 0 or tgt_f <= 0:
        raise ValueError("Degenerate calibration activations")
    scale = tgt_f / src_f
    rank = int(np.sum(svals > 1e-8 * svals[0]) if len(svals) else 0)
    fit = Alignment(mx.astype(np.float64), my.astype(np.float64), rotation, scale)
    diag = AlignmentDiagnostics(
        singular_values=svals.tolist(),
        rank=rank,
        source_frobenius=src_f,
        target_frobenius=tgt_f,
        scale=scale,
        source_dim=x.shape[1],
        target_dim=y.shape[1],
    )
    return fit, diag


def transform_to_torch(fit: Alignment, vector, *, dtype, device):
    import torch

    arr = np.asarray(vector, dtype=np.float64)
    out = fit.transform(arr.reshape(1, -1))[0]
    return torch.tensor(out, dtype=dtype, device=device)
