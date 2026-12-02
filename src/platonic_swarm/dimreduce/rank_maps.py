"""Calibration-only low-rank interfaces for validated 002 Frobenius maps (003b).

Rank objects (distinct):
  * **R_full** — original 002 semi-orthogonal factor ``R = U @ Vt`` from the thin
    SVD of the centered cross-covariance (may include near-null orthogonal
    completion beyond the numerical spectrum).
  * **r** — numerical cross-covariance rank (singular values above relative
    tolerance), bounded by ``min(d_in, d_out, n_cal - 1)``.
  * **R_r** — calibration-supported map ``U[:, :r] @ Vt[:r, :]`` of exact
    numerical rank ``r`` (no null-space completion). Always evaluated as its
    own condition even when ``r`` is absent from the nominal grid.

Nominal compression grid: 8, 16, 32, 64, 128 (clipped/deduplicated to
``1..r``). The original full-map baseline is **not** a compression candidate.
``R_r`` qualifies only when ``operator_rank(R_r) < operator_rank(R_full)``.

Primary truncation keeps the exact 002 Frobenius scale and means.
Factorized encode/decode (``U_k``, ``Vt_k``) must reproduce the dense rank-k
map within float64 tolerance.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from platonic_swarm.causal.maps import AlignmentDiagnostics, fit_frobenius_alignment
from platonic_swarm.geometry import Alignment

RANK_GRID = (8, 16, 32, 64, 128)
SVAL_REL_TOL = 1e-8
SHUFFLE_FULL_SEEDS = (200, 201, 202)
SHUFFLE_RANK_SEED_BASE = 300


@dataclass
class FactorizedMap:
    """Static interface factors for rank-k encode/decode."""

    source_mean: np.ndarray
    target_mean: np.ndarray
    u: np.ndarray  # d_in × k
    vt: np.ndarray  # k × d_out
    scale: float
    rank: int
    label: str

    def dense_alignment(self) -> Alignment:
        return Alignment(
            self.source_mean.astype(np.float64),
            self.target_mean.astype(np.float64),
            (self.u @ self.vt).astype(np.float64),
            float(self.scale),
        )

    def encode(self, x) -> np.ndarray:
        x = np.asarray(x, dtype=np.float64)
        single = x.ndim == 1
        if single:
            x = x.reshape(1, -1)
        z = (x - self.source_mean) @ self.u
        return z[0] if single else z

    def decode(self, z) -> np.ndarray:
        z = np.asarray(z, dtype=np.float64)
        single = z.ndim == 1
        if single:
            z = z.reshape(1, -1)
        y = (z @ self.vt) * float(self.scale) + self.target_mean
        return y[0] if single else y

    def transform(self, x) -> np.ndarray:
        return self.decode(self.encode(x))


@dataclass
class RankMapBundle:
    full: Alignment
    supported: Alignment
    factors_full: FactorizedMap
    factors_supported: FactorizedMap
    by_rank: dict[int, Alignment]
    factors_by_rank: dict[int, FactorizedMap]
    retained_crosscov_energy: dict[int, float]
    singular_values: list[float]
    numerical_rank: int
    operator_rank_full: int
    operator_rank_supported: int
    n_cal: int
    diagnostics: AlignmentDiagnostics
    grid_nominal: list[int]
    convention: str = "map_svd"
    notes: list[str] = field(default_factory=list)


def operator_rank(rotation: np.ndarray, *, tol: float | None = None) -> int:
    rot = np.asarray(rotation, dtype=np.float64)
    if tol is None:
        return int(np.linalg.matrix_rank(rot, tol=1e-8))
    return int(np.linalg.matrix_rank(rot, tol=tol))


def numerical_crosscov_rank(svals: np.ndarray, n_cal: int, d_in: int, d_out: int) -> int:
    svals = np.asarray(svals, dtype=np.float64)
    cap = max(min(int(n_cal) - 1, d_in, d_out, len(svals)), 0)
    if len(svals) == 0 or svals[0] <= 0:
        return 0
    sig = int(np.sum(svals > SVAL_REL_TOL * svals[0]))
    return int(min(sig, cap))


def clip_compression_grid(requested, numerical_rank: int) -> list[int]:
    """Clip nominal grid to [1, numerical_rank]; do **not** force-include full/r."""
    nr = max(int(numerical_rank), 0)
    out = []
    for r in requested:
        k = int(r)
        if k < 1 or k > nr:
            continue
        if k not in out:
            out.append(k)
    return sorted(out)


def clip_rank_grid(requested, numerical_rank: int) -> list[int]:
    """Backward-compatible helper: compression grid only (no implicit full)."""
    return clip_compression_grid(requested, numerical_rank)


def _factors_from_svd(mx, my, u, vt, scale, rank: int, label: str) -> FactorizedMap:
    k = int(rank)
    return FactorizedMap(
        source_mean=np.asarray(mx, dtype=np.float64),
        target_mean=np.asarray(my, dtype=np.float64),
        u=np.asarray(u[:, :k], dtype=np.float64),
        vt=np.asarray(vt[:k, :], dtype=np.float64),
        scale=float(scale),
        rank=k,
        label=label,
    )


def fit_full_and_truncate(x, y, ranks=RANK_GRID) -> RankMapBundle:
    """Fit 002 full map, supported R_r, and truncated maps on the nominal grid."""
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    full, diag = fit_frobenius_alignment(x, y)
    mx, my = full.source_mean, full.target_mean
    a, b = x - mx, y - my
    u, svals, vt = np.linalg.svd(a.T @ b, full_matrices=False)
    n_cal = len(x)
    r = numerical_crosscov_rank(svals, n_cal, x.shape[1], y.shape[1])
    # Factors for full thin SVD (orthogonal completion of all thin modes)
    k_thin = u.shape[1]
    factors_full = _factors_from_svd(mx, my, u, vt, full.scale, k_thin, "R_full")
    # Rebuild full from factors to guarantee consistency with encode/decode
    full = factors_full.dense_alignment()
    op_full = operator_rank(full.rotation)

    if r < 1:
        raise ValueError("Degenerate numerical cross-covariance rank")
    factors_r = _factors_from_svd(mx, my, u, vt, full.scale, r, "R_r")
    supported = factors_r.dense_alignment()
    op_r = operator_rank(supported.rotation)

    grid = clip_compression_grid(ranks, r)
    total = float(np.sum(svals**2)) if len(svals) else 0.0
    by_rank: dict[int, Alignment] = {}
    factors_by_rank: dict[int, FactorizedMap] = {}
    retained: dict[int, float] = {}
    for k in grid:
        fac = _factors_from_svd(mx, my, u, vt, full.scale, k, f"R_{k}")
        factors_by_rank[k] = fac
        by_rank[k] = fac.dense_alignment()
        retained[k] = float(np.sum(svals[:k] ** 2) / total) if total > 0 else 0.0
    retained[r] = float(np.sum(svals[:r] ** 2) / total) if total > 0 else 0.0
    retained[k_thin] = 1.0 if total > 0 else 0.0

    notes = [
        "R_full is the exact 002 semi-orthogonal Frobenius map (thin U@Vt).",
        "R_r is calibration-supported truncation at numerical cross-covariance rank.",
        "Nominal grid maps are R_k for k in clipped {8,16,32,64,128}; full baseline excluded from compression candidates.",
    ]
    return RankMapBundle(
        full=full,
        supported=supported,
        factors_full=factors_full,
        factors_supported=factors_r,
        by_rank=by_rank,
        factors_by_rank=factors_by_rank,
        retained_crosscov_energy=retained,
        singular_values=svals.tolist(),
        numerical_rank=r,
        operator_rank_full=op_full,
        operator_rank_supported=op_r,
        n_cal=n_cal,
        diagnostics=diag,
        grid_nominal=grid,
        convention="map_svd",
        notes=notes,
    )


def verify_factorized_matches_dense(fac: FactorizedMap, x, *, atol=1e-9, rtol=1e-9) -> dict:
    x = np.asarray(x, dtype=np.float64)
    dense = fac.dense_alignment().transform(x)
    fact = fac.transform(x)
    err = float(np.max(np.abs(dense - fact)))
    return {
        "ok": bool(np.allclose(dense, fact, atol=atol, rtol=rtol)),
        "max_abs_err": err,
        "rank": fac.rank,
        "label": fac.label,
    }


def matched_random_orthonormal_map(
    full: Alignment,
    *,
    rank: int,
    seed: int,
) -> Alignment:
    """Independent random orthonormal factors at rank k; same means/scale."""
    rng = np.random.default_rng(seed)
    d_in = int(full.rotation.shape[0])
    d_out = int(full.rotation.shape[1])
    k = min(int(rank), d_in, d_out)
    if k < 1:
        raise ValueError("rank must be >= 1")
    q_in, _ = np.linalg.qr(rng.normal(size=(d_in, k)), mode="reduced")
    q_out, _ = np.linalg.qr(rng.normal(size=(d_out, k)), mode="reduced")
    rot = q_in @ q_out.T
    return Alignment(
        full.source_mean.astype(np.float64),
        full.target_mean.astype(np.float64),
        rot.astype(np.float64),
        float(full.scale),
    )


def matched_random_projection_of_alignment(
    full: Alignment,
    factors: FactorizedMap,
    *,
    rank: int,
    seed: int,
) -> Alignment:
    """Random rank-k projection of the learned alignment factors.

    Draws random orthonormal ``Q_in (d_in×k)`` and ``Q_out (d_out×k)`` and forms
    ``R = Q_in @ Q_in.T @ R_learned @ Q_out @ Q_out.T`` truncated via the
    learned thin factors when available; equivalently projects ``U``/``Vt``:
    ``(Q_in @ Q_in.T @ U_k) @ (Vt_k @ Q_out @ Q_out.T)`` using the rank-k
    learned factors when ``factors.rank >= k``, else the provided factors.
    """
    rng = np.random.default_rng(seed)
    d_in = int(full.rotation.shape[0])
    d_out = int(full.rotation.shape[1])
    k = min(int(rank), d_in, d_out, factors.u.shape[1], factors.vt.shape[0])
    if k < 1:
        raise ValueError("rank must be >= 1")
    q_in, _ = np.linalg.qr(rng.normal(size=(d_in, k)), mode="reduced")
    q_out, _ = np.linalg.qr(rng.normal(size=(d_out, k)), mode="reduced")
    u_k = factors.u[:, :k]
    vt_k = factors.vt[:k, :]
    u_proj = q_in @ (q_in.T @ u_k)
    vt_proj = (vt_k @ q_out) @ q_out.T
    # Re-orthonormalize thin factors via SVD of the projected map
    rot_proj = u_proj @ vt_proj
    u2, _, vt2 = np.linalg.svd(rot_proj, full_matrices=False)
    kk = min(k, u2.shape[1])
    rot = u2[:, :kk] @ vt2[:kk, :]
    return Alignment(
        full.source_mean.astype(np.float64),
        full.target_mean.astype(np.float64),
        rot.astype(np.float64),
        float(full.scale),
    )


# Alias used by earlier prep code / tests
def matched_random_subspace_map(full, *, rank, seed, source_dim=None):
    return matched_random_orthonormal_map(full, rank=rank, seed=seed)


def shuffled_full_maps(x, y, seeds=SHUFFLE_FULL_SEEDS) -> list[Alignment]:
    """Original full-map shuffled calibration correspondence controls."""
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    out = []
    for seed in seeds:
        rng = np.random.default_rng(seed)
        perm = rng.permutation(len(y))
        fit, _ = fit_frobenius_alignment(x, y[perm])
        out.append(fit)
    return out


def shuffled_rank_maps(
    x, y, rank: int, *, n_maps: int = 3, seed_base: int = SHUFFLE_RANK_SEED_BASE
) -> list[Alignment]:
    """Rank-matched shuffled maps: shuffle targets, fit, truncate to rank k."""
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    out = []
    for i in range(n_maps):
        rng = np.random.default_rng(seed_base + int(rank) * 10 + i)
        perm = rng.permutation(len(y))
        bundle = fit_full_and_truncate(x, y[perm], ranks=(rank,))
        if rank in bundle.by_rank:
            out.append(bundle.by_rank[rank])
        else:
            # rank may exceed shuffled numerical rank — use supported
            out.append(bundle.supported)
    return out


def source_pca_then_map(x, y, rank: int) -> tuple[Alignment, dict]:
    """Secondary: PCA on centered source, fit map in k-space, lift to ambient."""
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    mx, my = x.mean(0), y.mean(0)
    a, b = x - mx, y - my
    _, s_src, vt_src = np.linalg.svd(a, full_matrices=False)
    k = min(int(rank), a.shape[1], max(a.shape[0], 1), len(s_src))
    if k < 1:
        raise ValueError("rank must be >= 1")
    p = vt_src[:k, :].T
    a_k = a @ p
    fit_k, diag_k = fit_frobenius_alignment(a_k, b)
    rot = p @ fit_k.rotation
    fit = Alignment(mx, my, rot, float(fit_k.scale))
    total = float(np.sum(s_src**2))
    meta = {
        "convention": "source_pca",
        "rank": k,
        "source_activation_explained_variance": float(np.sum(s_src[:k] ** 2) / total)
        if total > 0
        else 0.0,
        "reduced_diagnostics": {
            "singular_values": diag_k.singular_values,
            "rank": diag_k.rank,
            "scale": diag_k.scale,
        },
    }
    return fit, meta


def interface_storage_report(
    fac: FactorizedMap,
    *,
    dtype_bytes: int = 4,
    metadata_bytes: int = 64,
) -> dict:
    """Separate per-message latent payload from static factors / dense baseline."""
    k = fac.rank
    d_in = fac.u.shape[0]
    d_out = fac.vt.shape[1]
    static_u = d_in * k * dtype_bytes
    static_vt = k * d_out * dtype_bytes
    static_means = (d_in + d_out) * dtype_bytes
    static_scale = dtype_bytes
    dense = d_in * d_out * dtype_bytes + static_means + static_scale
    per_message_payload = k * dtype_bytes + metadata_bytes
    return {
        "rank": k,
        "label": fac.label,
        "dtype_bytes": dtype_bytes,
        "per_message_latent_payload_bytes": per_message_payload,
        "per_message_note": "k latent coords + transmitted metadata; not model weights",
        "static_encoder_u_bytes": static_u,
        "static_decoder_vt_bytes": static_vt,
        "static_means_scale_bytes": static_means + static_scale,
        "static_factors_total_bytes": static_u + static_vt + static_means + static_scale,
        "dense_baseline_storage_bytes": dense,
        "metadata_bytes_assumed": metadata_bytes,
    }


def interface_bytes(rank: int, source_dim: int, target_dim: int, *, dtype_bytes: int = 4) -> dict:
    """Legacy aggregate estimate; prefer interface_storage_report for reporting."""
    u_bytes = source_dim * rank * dtype_bytes
    vt_bytes = rank * target_dim * dtype_bytes
    means = (source_dim + target_dim) * dtype_bytes
    scale = dtype_bytes
    return {
        "rank": rank,
        "dtype_bytes": dtype_bytes,
        "u_bytes": u_bytes,
        "vt_bytes": vt_bytes,
        "means_and_scale_bytes": means + scale,
        "total_bytes": u_bytes + vt_bytes + means + scale,
        "per_message_latent_payload_bytes": rank * dtype_bytes,
        "note": "Static factors total; payload is k coords only.",
    }
