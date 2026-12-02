"""003b retention gates, decision taxonomy, and min-rank selection."""
from __future__ import annotations

from collections import Counter, defaultdict

import numpy as np

from platonic_swarm.audit.bootstrap import (
    cluster_mean_bootstrap,
    connected_components,
    effective_cluster_count,
    leave_one_cluster_out,
    paired_mean_bootstrap,
)
from platonic_swarm.audit.provenance import geographic_region

RETENTION_FRACTION = 0.90
BOOTSTRAP_N = 10_000
BOOTSTRAP_SEED = 42
HARM_THRESHOLD_NATS = 0.5
# Two-sided 95% percentile LB uses the 2.5th percentile of bootstrap means.
# This is NOT a one-sided α=0.05 lower bound (which would be the 5th percentile).
CI_NOTE = (
    "Primary gates use two-sided 95% percentile bootstrap LB (2.5th percentile). "
    "This is distinct from a one-sided α=0.05 LB (5th percentile)."
)


def retention_surplus(compressed_gain, full_gain, *, fraction: float = RETENTION_FRACTION):
    """Paired values of compressed − fraction × full (same pairs)."""
    c = np.asarray(compressed_gain, dtype=float)
    f = np.asarray(full_gain, dtype=float)
    if len(c) == 0 or len(c) != len(f):
        raise ValueError("compressed/full length mismatch or empty")
    if not (np.isfinite(c).all() and np.isfinite(f).all()):
        raise ValueError("Nonfinite gains")
    return c - float(fraction) * f


def _validate_paired(name, values, n_expected: int | None = None):
    arr = np.asarray(values, dtype=float)
    if n_expected is not None and len(arr) != n_expected:
        raise ValueError(f"{name}: length {len(arr)} != expected {n_expected}")
    if not np.isfinite(arr).all():
        raise ValueError(f"{name}: nonfinite values")
    return arr


def decide_rank_retention(
    *,
    full_primary: list[float] | np.ndarray,
    compressed_primary: list[float] | np.ndarray,
    compressed_vs_shuffled: list[float] | np.ndarray | None = None,
    within_recipient_primary: list[float] | np.ndarray | None = None,
    rank: int,
    operator_rank: int | None = None,
    baseline_operator_rank: int | None = None,
    eligible_rows: list[dict] | None = None,
    fraction: float = RETENTION_FRACTION,
    seed: int = BOOTSTRAP_SEED,
    n_resamples: int = BOOTSTRAP_N,
    harm_threshold: float = HARM_THRESHOLD_NATS,
    claim_mode: str = "exploratory",
    raw_compressed_gain: list[float] | np.ndarray | None = None,
    raw_full_gain: list[float] | np.ndarray | None = None,
    full_shuffle_mean: list[float] | np.ndarray | None = None,
    # Deprecated aliases — ignored if raw_* provided; do not use for primary math
    common_null_compressed: list[float] | np.ndarray | None = None,
    common_null_full: list[float] | np.ndarray | None = None,
    require_within_control: bool = True,
) -> dict:
    """Primary 003b decision for one compressed rank.

    Taxonomy:
      * inconclusive — empty/compromised data, unreliable full-map denominator,
        missing/failed within-recipient positive control, or missing essential controls
      * fail_null_causal — full map OK but compressed-vs-shuffled LB ≤ 0
      * fail_retention — causal OK but retention surplus LB ≤ 0
      * pass / pass_cluster_fragile — all primary gates pass

    Gates (scientific retention success):
      1. Within-recipient positive control LB > 0 (**mandatory**)
      2. Full-map primary LB > 0
      3. Compressed-vs-shuffled LB > 0
      4. Retention surplus LB > 0

    Common-null sensitivity (descriptive only) uses raw gains:
      (G_k − S_full) − 0.9·(G_full − S_full)
    where G_* are patched−clean gains and S_full is mean full-map shuffled gain.
    Primary matched-null estimands are unchanged.
    """
    if claim_mode not in {"exploratory", "confirmatory"}:
        raise ValueError("claim_mode must be exploratory or confirmatory")

    full = np.asarray(full_primary, dtype=float)
    if len(full) == 0:
        return {
            "status": "inconclusive",
            "scientific_retention_success": False,
            "confirmatory_success": False,
            "reasons": ["empty_eligible"],
            "taxonomy": "inconclusive_empty",
            "rank": int(rank),
            "claim_mode": claim_mode,
            "ci_note": CI_NOTE,
        }

    if require_within_control and within_recipient_primary is None:
        return {
            "status": "inconclusive",
            "scientific_retention_success": False,
            "confirmatory_success": False,
            "reasons": ["missing_within_recipient_positive_control"],
            "taxonomy": "inconclusive_compromised",
            "rank": int(rank),
            "claim_mode": claim_mode,
            "ci_note": CI_NOTE,
        }

    try:
        full = _validate_paired("full_primary", full)
        comp = _validate_paired("compressed_primary", compressed_primary, len(full))
        vs_shuf = _validate_paired(
            "compressed_vs_shuffled",
            compressed_vs_shuffled if compressed_vs_shuffled is not None else comp,
            len(full),
        )
        within = _validate_paired(
            "within_recipient_primary", within_recipient_primary, len(full)
        )
    except ValueError as exc:
        return {
            "status": "inconclusive",
            "scientific_retention_success": False,
            "confirmatory_success": False,
            "reasons": ["compromised_data", str(exc)],
            "taxonomy": "inconclusive_compromised",
            "rank": int(rank),
            "claim_mode": claim_mode,
            "ci_note": CI_NOTE,
        }

    if eligible_rows is not None and len(eligible_rows) != len(full):
        return {
            "status": "inconclusive",
            "scientific_retention_success": False,
            "confirmatory_success": False,
            "reasons": ["eligible_rows_length_mismatch"],
            "taxonomy": "inconclusive_compromised",
            "rank": int(rank),
            "claim_mode": claim_mode,
            "ci_note": CI_NOTE,
        }

    full_boot = paired_mean_bootstrap(full, seed=seed, n_resamples=n_resamples)
    vs_boot = paired_mean_bootstrap(vs_shuf, seed=seed, n_resamples=n_resamples)
    surplus = retention_surplus(comp, full, fraction=fraction)
    ret_boot = paired_mean_bootstrap(surplus, seed=seed, n_resamples=n_resamples)
    harm_boot = paired_mean_bootstrap(comp - full, seed=seed, n_resamples=n_resamples)

    within_boot = paired_mean_bootstrap(within, seed=seed, n_resamples=n_resamples)
    within_ok = within_boot["bootstrap_95"][0] > 0

    full_ok = full_boot["bootstrap_95"][0] > 0
    vs_ok = vs_boot["bootstrap_95"][0] > 0
    retention_ok = ret_boot["bootstrap_95"][0] > 0
    harm_excluded = harm_boot["bootstrap_95"][0] > -float(harm_threshold)

    # Unreliable denominator: near-zero mean or failed full gate → inconclusive
    mean_full = float(full.mean())
    unreliable_full = (not full_ok) or abs(mean_full) < 1e-6

    reasons = []
    taxonomy = None
    if not within_ok:
        reasons.append("within_recipient_lb_not_positive")
        taxonomy = "inconclusive_positive_control"
    if unreliable_full:
        reasons.append("unreliable_full_map_denominator")
        if abs(mean_full) < 1e-6:
            reasons.append("near_zero_full_map_mean")
        if taxonomy is None:
            taxonomy = "inconclusive_unreliable_denominator"
    if not vs_ok and taxonomy is None:
        reasons.append("compressed_vs_shuffled_lb_not_positive")
        taxonomy = "fail_null_causal"
    if not retention_ok and taxonomy is None:
        reasons.append("retention_lb_not_positive")
        taxonomy = "fail_retention"

    # Cluster sensitivity on every essential gate
    cluster = {}
    fragile = {}
    if eligible_rows is not None:
        gate_series = {
            "full_primary": full,
            "compressed_vs_shuffled": vs_shuf,
            "retention_surplus": surplus,
            "within_recipient": within,
        }
        for gname, vals in gate_series.items():
            summary, frag = _cluster_sensitivity(
                vals, eligible_rows, seed=seed, n_resamples=n_resamples
            )
            cluster[gname] = summary
            fragile[gname] = frag
        if any(any(v.values()) for v in fragile.values()):
            reasons.append("cluster_robust_fragile")

    # Common-null sensitivity from raw gains (never from already-adjusted primaries)
    common_null = None
    if (
        raw_compressed_gain is not None
        and raw_full_gain is not None
        and full_shuffle_mean is not None
    ):
        g_k = _validate_paired("raw_compressed_gain", raw_compressed_gain, len(full))
        g_full = _validate_paired("raw_full_gain", raw_full_gain, len(full))
        s_full = _validate_paired("full_shuffle_mean", full_shuffle_mean, len(full))
        # (G_k - S_full) - 0.9 * (G_full - S_full)
        surplus_c = (g_k - s_full) - float(fraction) * (g_full - s_full)
        common_null = {
            "retention_surplus_common_null": paired_mean_bootstrap(
                surplus_c, seed=seed, n_resamples=n_resamples
            ),
            "formula": "(G_k - S_full) - retention_fraction * (G_full - S_full)",
            "note": (
                "Descriptive only. Primary surplus uses matched per-rank shuffled nulls; "
                "do not subtract S_full from already matched-null-adjusted primaries."
            ),
        }
    elif common_null_compressed is not None or common_null_full is not None:
        common_null = {
            "error": "deprecated_common_null_args_ignored",
            "note": "Pass raw_compressed_gain, raw_full_gain, full_shuffle_mean instead.",
        }

    inconclusive = (not within_ok) or unreliable_full
    success = (not inconclusive) and vs_ok and retention_ok

    if inconclusive:
        status = "inconclusive"
        if taxonomy is None:
            taxonomy = "inconclusive"
    elif success and any(any(v.values()) for v in fragile.values()):
        status = "pass_cluster_fragile"
        taxonomy = "qualified_pass_cluster_fragile"
    elif success:
        status = "pass"
        taxonomy = "qualified_pass"
    else:
        status = "fail"
        if taxonomy is None:
            taxonomy = "fail"

    if len(full) < 30:
        reasons.append("insufficient_power_annotation")

    # Compression genuineness annotation
    genuinely_compressed = True
    if operator_rank is not None and baseline_operator_rank is not None:
        genuinely_compressed = int(operator_rank) < int(baseline_operator_rank)
        if not genuinely_compressed:
            reasons.append("not_genuinely_lower_rank_than_baseline")
            success = False
            if status in {"pass", "pass_cluster_fragile"}:
                status = "fail"
                taxonomy = "fail_not_compressed"

    confirmatory_success = bool(success) and claim_mode == "confirmatory"

    return {
        "status": status,
        "scientific_retention_success": bool(success),
        "confirmatory_success": confirmatory_success,
        "taxonomy": taxonomy,
        "rank": int(rank),
        "operator_rank": operator_rank,
        "baseline_operator_rank": baseline_operator_rank,
        "genuinely_compressed": genuinely_compressed,
        "retention_fraction": float(fraction),
        "n": len(full),
        "claim_mode": claim_mode,
        "full_primary": full_boot,
        "compressed_primary_mean": float(comp.mean()),
        "compressed_vs_shuffled": vs_boot,
        "within_recipient": within_boot,
        "retention_surplus": ret_boot,
        "compressed_minus_full": harm_boot,
        "gates": {
            "within_recipient_lb_gt_0": within_ok,
            "full_lb_gt_0": full_ok,
            "compressed_vs_shuffled_lb_gt_0": vs_ok,
            "retention_lb_gt_0": retention_ok,
            "harm_excluded": harm_excluded,
            "unreliable_full_denominator": unreliable_full,
        },
        "reasons": reasons,
        "cluster_sensitivity": cluster,
        "fragile_bits": fragile,
        "common_null_sensitivity": common_null,
        "ci_note": CI_NOTE,
        "notes": (
            "Pair-level primary analysis retained. Cluster schemes are robustness-only "
            "and cannot upgrade a fail. Exploratory mode cannot claim confirmatory success."
        ),
    }


def select_rank_on_development(
    per_rank: dict[int, dict],
    *,
    require_gates: bool = True,
    baseline_operator_rank: int | None = None,
    exclude_ranks: set[int] | None = None,
) -> dict:
    """Select the **minimum** genuinely compressed rank that passes all gates.

    Excludes the original full-map baseline. ``R_r`` / any candidate may qualify
    only when genuinely lower-rank than the original operator. If none pass,
    returns selected_rank=None (no confirmatory candidate).
    """
    exclude = set(exclude_ranks or ())
    candidates = []
    for rank, dec in per_rank.items():
        r = int(rank)
        if r in exclude:
            continue
        if baseline_operator_rank is not None:
            op = dec.get("operator_rank")
            if op is None:
                op = r
            if int(op) >= int(baseline_operator_rank):
                continue
        if dec.get("genuinely_compressed") is False:
            continue
        gates = dec.get("gates") or {}
        if require_gates:
            if gates.get("unreliable_full_denominator"):
                continue
            if not gates.get("within_recipient_lb_gt_0"):
                continue
            if not (
                gates.get("full_lb_gt_0")
                and gates.get("compressed_vs_shuffled_lb_gt_0")
                and gates.get("retention_lb_gt_0")
            ):
                continue
            if not dec.get("scientific_retention_success", False):
                continue
        candidates.append(r)
    if not candidates:
        return {
            "selected_rank": None,
            "reason": "no_genuinely_compressed_rank_passed_development_gates",
            "n_candidates": 0,
            "ordered": [],
            "action": "stop_for_redesign_or_review",
        }
    ordered = sorted(candidates)
    best = ordered[0]
    return {
        "selected_rank": best,
        "reason": "minimum_genuinely_compressed_rank_passing_all_gates",
        "n_candidates": len(ordered),
        "ordered": [{"rank": r} for r in ordered],
        "action": "freeze_selected_rank_before_sealed_test",
    }


def _answer_component_ids(rows: list[dict]) -> list[str]:
    answer_to_pairs: dict = defaultdict(list)
    for i, row in enumerate(rows):
        p = row.get("pair", row)
        answer_to_pairs[str(p["donor_answer"]).casefold()].append(i)
        answer_to_pairs[str(p["recipient_answer"]).casefold()].append(i)
    comps = connected_components(answer_to_pairs)
    node_to_comp = {}
    for cid, members in comps.items():
        label = f"anscomp:{cid}"
        for m in members:
            node_to_comp[m] = label
    return [node_to_comp[i] for i in range(len(rows))]


def _cluster_sensitivity(values, eligible_rows, *, seed, n_resamples):
    donor = [geographic_region(r.get("pair", r)["donor_id"]) for r in eligible_rows]
    recip = [geographic_region(r.get("pair", r)["recipient_id"]) for r in eligible_rows]
    answers = _answer_component_ids(eligible_rows)
    schemes = {
        "donor_region": cluster_mean_bootstrap(values, donor, seed=seed, n_resamples=n_resamples),
        "recipient_region": cluster_mean_bootstrap(values, recip, seed=seed, n_resamples=n_resamples),
        "shared_answer_component": cluster_mean_bootstrap(
            values, answers, seed=seed, n_resamples=n_resamples
        ),
    }
    fragile = {name: schemes[name]["bootstrap_95"][0] <= 0 for name in schemes}
    summary = {}
    for name, ids in (
        ("donor_region", donor),
        ("recipient_region", recip),
        ("shared_answer_component", answers),
    ):
        summary[name] = {
            "mean": schemes[name]["mean"],
            "bootstrap_95": schemes[name]["bootstrap_95"],
            "n_clusters": schemes[name].get("n_clusters"),
            "n_eff": effective_cluster_count(list(Counter(ids).values())),
            "leave_one_out": leave_one_cluster_out(values, ids),
            "limitation": (
                "Crossed donor×recipient interaction cells are not independent units; "
                "pair-level primary retained."
            ),
        }
    return summary, fragile
