"""Affine Procrustes maps and composition for A→B→C vs direct A→C.

Composition here is mathematical map composition on residual vectors.
It is **not** a forward pass through the intermediate model B.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from platonic_swarm.causal.maps import fit_frobenius_alignment
from platonic_swarm.geometry import Alignment


@dataclass
class AffineMap:
    """Row-vector affine map: y = x @ weight + bias."""

    weight: np.ndarray  # (d_in, d_out)
    bias: np.ndarray  # (d_out,)
    scale: float | None = None
    source_dim: int | None = None
    target_dim: int | None = None
    kind: str = "affine"

    def transform(self, x):
        arr = np.asarray(x, dtype=np.float64)
        single = arr.ndim == 1
        if single:
            arr = arr.reshape(1, -1)
        if arr.shape[-1] != self.weight.shape[0]:
            raise ValueError(
                f"Input dim {arr.shape[-1]} != map source dim {self.weight.shape[0]}"
            )
        out = arr @ self.weight + self.bias
        return out[0] if single else out


def alignment_to_affine(fit: Alignment) -> AffineMap:
    """Convert centered scaled semi-orthogonal Alignment to an equivalent affine map."""
    weight = np.asarray(fit.rotation, dtype=np.float64) * float(fit.scale)
    bias = np.asarray(fit.target_mean, dtype=np.float64) - (
        np.asarray(fit.source_mean, dtype=np.float64) @ weight
    )
    return AffineMap(
        weight=weight,
        bias=bias,
        scale=float(fit.scale),
        source_dim=int(weight.shape[0]),
        target_dim=int(weight.shape[1]),
        kind="from_alignment",
    )


def compose_affine(first: AffineMap, second: AffineMap) -> AffineMap:
    """Compose second ∘ first (apply first, then second). Includes both scales/offsets."""
    if first.weight.shape[1] != second.weight.shape[0]:
        raise ValueError(
            f"Cannot compose dims {first.weight.shape} then {second.weight.shape}"
        )
    weight = first.weight @ second.weight
    bias = first.bias @ second.weight + second.bias
    scale = None
    if first.scale is not None and second.scale is not None:
        scale = float(first.scale) * float(second.scale)
    return AffineMap(
        weight=weight,
        bias=bias,
        scale=scale,
        source_dim=int(weight.shape[0]),
        target_dim=int(weight.shape[1]),
        kind="composed",
    )


def compose_alignments(ab: Alignment, bc: Alignment) -> AffineMap:
    """Compose A→B then B→C Alignments into one AffineMap on A→C space."""
    return compose_affine(alignment_to_affine(ab), alignment_to_affine(bc))


def fit_pair_maps(states_a, states_b, states_c):
    """Fit A→B, B→C, A→C Frobenius maps on matched calibration rows."""
    ab, ab_diag = fit_frobenius_alignment(states_a, states_b)
    bc, bc_diag = fit_frobenius_alignment(states_b, states_c)
    ac, ac_diag = fit_frobenius_alignment(states_a, states_c)
    composed = compose_alignments(ab, bc)
    return {
        "ab": ab,
        "bc": bc,
        "ac": ac,
        "composed_abc": composed,
        "diagnostics": {"ab": ab_diag.__dict__, "bc": bc_diag.__dict__, "ac": ac_diag.__dict__},
    }


def shuffled_chain_maps(states_a, states_b, states_c, *, seed: int = 0):
    """Fit AB/BC on the same vectors with shuffled B/C correspondence (negative control)."""
    rng = np.random.default_rng(seed)
    n = len(states_a)
    perm_b = rng.permutation(n)
    perm_c = rng.permutation(n)
    ab, _ = fit_frobenius_alignment(states_a, np.asarray(states_b)[perm_b])
    bc, _ = fit_frobenius_alignment(np.asarray(states_b), np.asarray(states_c)[perm_c])
    return compose_alignments(ab, bc)
