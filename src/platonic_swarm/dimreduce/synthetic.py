"""Synthetic known-rank maps and development fixtures for 003b validation."""
from __future__ import annotations

import numpy as np

from platonic_swarm.dimreduce.rank_maps import fit_full_and_truncate
from platonic_swarm.geometry import Alignment


def known_rank_calibration(n=80, d_in=64, d_out=48, true_rank=8, seed=0, noise=0.05):
    """Paired activations generated from an exact rank-k linear map + noise."""
    rng = np.random.default_rng(seed)
    x = rng.normal(size=(n, d_in))
    a = rng.normal(size=(d_in, true_rank))
    b = rng.normal(size=(true_rank, d_out))
    w = a @ b
    y = x @ w + noise * rng.normal(size=(n, d_out))
    return x, y, w


def synthetic_pair_gains(
    *,
    n_pairs: int = 40,
    full_mean: float = 1.4,
    retention: float = 0.95,
    noise: float = 0.3,
    seed: int = 0,
    within_mean: float = 3.0,
):
    """Paired full vs compressed primary gains with approximately known retention."""
    rng = np.random.default_rng(seed)
    full = full_mean + noise * rng.normal(size=n_pairs)
    compressed = retention * full + 0.05 * noise * rng.normal(size=n_pairs)
    shuffled = 0.1 * noise * rng.normal(size=n_pairs)
    within = within_mean + 0.2 * noise * rng.normal(size=n_pairs)
    rows = []
    for i in range(n_pairs):
        rows.append(
            {
                "pair": {
                    "donor_index": i,
                    "recipient_index": i + n_pairs,
                    "donor_id": f"wikidata_fr_dept:Q{i}",
                    "recipient_id": f"wikidata_de_district:Q{1000 + i}",
                    "donor_answer": f"City{i}",
                    "recipient_answer": f"Town{i}",
                    "unrelated_index": None,
                },
                "full_primary": float(full[i]),
                "compressed_primary": float(compressed[i]),
                "compressed_vs_shuffled": float(compressed[i] - shuffled[i]),
                "within_recipient_primary": float(within[i]),
                "common_null": float(shuffled[i]),
                "flip_full": bool(full[i] > 0.5),
                "flip_compressed": bool(compressed[i] > 0.5),
            }
        )
    return rows, full, compressed, within


def synthetic_dev_fixture(seed: int = 0) -> dict:
    """Multi-rank development fixture with known-rank calibration + paired gains."""
    x, y, _ = known_rank_calibration(true_rank=16, seed=seed, d_in=64, d_out=48, n=60)
    bundle = fit_full_and_truncate(x, y)
    rows_by_rank = {}
    # High retention at small ranks → min-rank selection should pick smallest passing
    for k in bundle.grid_nominal:
        # Slightly better retention at higher ranks, but all pass → select min
        ret = 0.96 + 0.001 * k
        rows, _, _, within = synthetic_pair_gains(
            n_pairs=40, retention=ret, seed=seed + k, full_mean=1.4
        )
        rows_by_rank[k] = rows
    within = [r["within_recipient_primary"] for r in next(iter(rows_by_rank.values()))]
    return {"x": x, "y": y, "bundle": bundle, "rows_by_rank": rows_by_rank, "within": within}


def verify_known_rank_recovery(true_rank=8, seed=1) -> dict:
    x, y, _ = known_rank_calibration(true_rank=true_rank, seed=seed)
    bundle = fit_full_and_truncate(x, y)
    ret = bundle.retained_crosscov_energy.get(true_rank, 0.0)
    full_r = bundle.full.rotation
    # Compare supported or truncated
    trunc = bundle.by_rank.get(true_rank, bundle.supported)
    fro_err = float(np.linalg.norm(full_r - trunc.rotation, "fro"))
    return {
        "true_rank": true_rank,
        "numerical_rank": bundle.numerical_rank,
        "operator_rank_full": bundle.operator_rank_full,
        "operator_rank_supported": bundle.operator_rank_supported,
        "retained_at_true": ret,
        "frobenius_full_minus_trunc": fro_err,
        "grid": sorted(bundle.by_rank.keys()),
        "ok": ret > 0.85 and (
            true_rank in bundle.by_rank or true_rank == bundle.numerical_rank
        ),
    }


def identity_alignment(d_in: int, d_out: int) -> Alignment:
    rot = np.eye(d_in, d_out)
    return Alignment(np.zeros(d_in), np.zeros(d_out), rot, 1.0)
