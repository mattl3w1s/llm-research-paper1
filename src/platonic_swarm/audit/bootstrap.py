"""Independent paired/cluster bootstrap (audit copy; do not call causal.stats)."""
from __future__ import annotations

import math
from collections import defaultdict

import numpy as np


def paired_mean_bootstrap(values, seed=42, n_resamples=10_000):
    """Percentile bootstrap of the mean; pair as the independent unit."""
    x = np.asarray(values, dtype=float)
    if len(x) == 0:
        raise ValueError("Empty values")
    if not np.isfinite(x).all():
        raise ValueError("Nonfinite values in bootstrap input")
    rng = np.random.default_rng(seed)
    samples = rng.integers(0, len(x), size=(n_resamples, len(x)))
    means = x[samples].mean(axis=1)
    lo, hi = np.quantile(means, [0.025, 0.975])
    return {
        "mean": float(x.mean()),
        "median": float(np.median(x)),
        "bootstrap_95": [float(lo), float(hi)],
        "n": len(x),
        "n_resamples": int(n_resamples),
        "seed": int(seed),
    }


def cluster_mean_bootstrap(values, cluster_ids, seed=42, n_resamples=10_000):
    """Resample whole clusters with replacement; within-cluster membership fixed.

    Empty clusters after a draw are skipped. If a resample yields no observations,
    that draw is dropped (recorded in n_empty_draws).
    """
    x = np.asarray(values, dtype=float)
    if len(x) == 0:
        raise ValueError("Empty values")
    if len(x) != len(cluster_ids):
        raise ValueError("values and cluster_ids length mismatch")
    if not np.isfinite(x).all():
        raise ValueError("Nonfinite values in bootstrap input")
    groups: dict = defaultdict(list)
    for i, cid in enumerate(cluster_ids):
        groups[cid].append(i)
    keys = list(groups.keys())
    if not keys:
        raise ValueError("No clusters")
    rng = np.random.default_rng(seed)
    means = []
    n_empty = 0
    for _ in range(n_resamples):
        draw = rng.choice(keys, size=len(keys), replace=True)
        idx = []
        for k in draw:
            idx.extend(groups[k])
        if not idx:
            n_empty += 1
            continue
        means.append(float(x[idx].mean()))
    if not means:
        raise ValueError("All cluster bootstrap draws empty")
    arr = np.asarray(means, dtype=float)
    lo, hi = np.quantile(arr, [0.025, 0.975])
    return {
        "mean": float(x.mean()),
        "median": float(np.median(x)),
        "bootstrap_95": [float(lo), float(hi)],
        "n": len(x),
        "n_clusters": len(keys),
        "n_resamples": int(n_resamples),
        "n_empty_draws": int(n_empty),
        "seed": int(seed),
        "cluster_size_min": int(min(len(v) for v in groups.values())),
        "cluster_size_max": int(max(len(v) for v in groups.values())),
        "cluster_size_median": float(np.median([len(v) for v in groups.values()])),
    }


def leave_one_cluster_out(values, cluster_ids):
    """Jackknife-style means omitting one cluster at a time."""
    x = np.asarray(values, dtype=float)
    groups: dict = defaultdict(list)
    for i, cid in enumerate(cluster_ids):
        groups[cid].append(i)
    out = []
    for cid, idxs in sorted(groups.items(), key=lambda kv: (-len(kv[1]), str(kv[0]))):
        mask = np.ones(len(x), dtype=bool)
        mask[idxs] = False
        if not mask.any():
            continue
        omitted = x[mask]
        out.append(
            {
                "omitted_cluster": cid,
                "omitted_n": len(idxs),
                "remaining_n": int(mask.sum()),
                "mean": float(omitted.mean()),
                "min": float(omitted.min()),
                "max": float(omitted.max()),
            }
        )
    return out


def connected_components(membership_lists):
    """Union-find over integer node ids; membership_lists maps label -> node ids."""
    parent: dict[int, int] = {}

    def find(x: int) -> int:
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    nodes: set[int] = set()
    for members in membership_lists.values():
        members = list(members)
        if not members:
            continue
        nodes.update(members)
        root = members[0]
        for m in members[1:]:
            union(root, m)
    comps: dict[int, list[int]] = defaultdict(list)
    for n in nodes:
        comps[find(n)].append(n)
    return comps


def effective_cluster_count(cluster_sizes):
    """Kish approximate n_eff = (sum n_c)^2 / sum n_c^2."""
    sizes = np.asarray(list(cluster_sizes), dtype=float)
    if len(sizes) == 0:
        return 0.0
    total = sizes.sum()
    if total <= 0:
        return 0.0
    return float((total ** 2) / (sizes ** 2).sum())


def monte_carlo_se_of_quantile(n_resamples: int) -> float:
    """Rough binomial SE for a 2.5% quantile probability (informational)."""
    p = 0.025
    return float(math.sqrt(p * (1 - p) / max(n_resamples, 1)))
