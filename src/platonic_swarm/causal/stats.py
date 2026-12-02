"""Paired bootstrap utilities for causal margins."""
from __future__ import annotations

import numpy as np


def paired_mean_bootstrap(values, seed=42, n_resamples=10_000):
    x = np.asarray(values, dtype=float)
    if len(x) == 0:
        raise ValueError("Empty values")
    rng = np.random.default_rng(seed)
    samples = rng.integers(0, len(x), size=(n_resamples, len(x)))
    means = x[samples].mean(axis=1)
    lo, hi = np.quantile(means, [0.025, 0.975])
    return {
        "mean": float(x.mean()),
        "median": float(np.median(x)),
        "bootstrap_95": [float(lo), float(hi)],
        "n": len(x),
    }
