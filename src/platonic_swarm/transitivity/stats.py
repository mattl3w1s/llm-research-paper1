"""003a sealed analysis: rate NI, causal success hierarchy, attrition."""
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

NI_MARGIN = 0.10
HARM_THRESHOLD_NATS = 0.5
BOOTSTRAP_N = 10_000
BOOTSTRAP_SEED = 42
ELIGIBLE_FLOOR = 505
ATTRITION_COMPROMISE = 0.05


def paired_rate_difference_bootstrap(
    composed_flags,
    direct_flags,
    *,
    seed: int = BOOTSTRAP_SEED,
    n_resamples: int = BOOTSTRAP_N,
):
    """Bootstrap mean(composed − direct) for paired Bernoulli indicators."""
    c = np.asarray(composed_flags, dtype=float)
    d = np.asarray(direct_flags, dtype=float)
    if len(c) == 0 or len(c) != len(d):
        raise ValueError("composed/direct flags length mismatch or empty")
    if not (np.isfinite(c).all() and np.isfinite(d).all()):
        raise ValueError("Nonfinite rate flags")
    diffs = c - d
    rng = np.random.default_rng(seed)
    samples = rng.integers(0, len(diffs), size=(n_resamples, len(diffs)))
    means = diffs[samples].mean(axis=1)
    # Two-sided 95% percentile interval: 2.5th / 97.5th.
    lo, hi = np.quantile(means, [0.025, 0.975])
    # One-sided 95% lower bound (α=0.05): 5th percentile — not the two-sided LB.
    lo_one = float(np.quantile(means, 0.05))
    return {
        "composed_rate": float(c.mean()),
        "direct_rate": float(d.mean()),
        "rate_difference": float(diffs.mean()),
        "bootstrap_95": [float(lo), float(hi)],
        "bootstrap_95_note": "two-sided percentile interval (2.5%, 97.5%)",
        "one_sided_95_lb": lo_one,
        "one_sided_95_lb_note": "5th percentile of bootstrap means (α=0.05 one-sided)",
        "n": len(diffs),
        "n_resamples": int(n_resamples),
        "seed": int(seed),
        "n_discordant": int(np.sum(c != d)),
        "pi_discordant": float(np.mean(c != d)),
    }


def cluster_rate_difference_bootstrap(
    composed_flags,
    direct_flags,
    cluster_ids,
    *,
    seed: int = BOOTSTRAP_SEED,
    n_resamples: int = BOOTSTRAP_N,
):
    c = np.asarray(composed_flags, dtype=float)
    d = np.asarray(direct_flags, dtype=float)
    diffs = c - d
    return cluster_mean_bootstrap(diffs, cluster_ids, seed=seed, n_resamples=n_resamples)


def _answer_component_ids(rows: list[dict]) -> list[str]:
    answer_to_pairs: dict = defaultdict(list)
    for i, row in enumerate(rows):
        p = row["pair"]
        answer_to_pairs[str(p["donor_answer"]).casefold()].append(i)
        answer_to_pairs[str(p["recipient_answer"]).casefold()].append(i)
    comps = connected_components(answer_to_pairs)
    node_to_comp = {}
    for cid, members in comps.items():
        label = f"anscomp:{cid}"
        for m in members:
            node_to_comp[m] = label
    return [node_to_comp[i] for i in range(len(rows))]


def _cluster_schemes_for_values(values, eligible_rows, *, seed, n_resamples):
    donor = [geographic_region(r["pair"]["donor_id"]) for r in eligible_rows]
    recip = [geographic_region(r["pair"]["recipient_id"]) for r in eligible_rows]
    interaction = [f"{a}->{b}" for a, b in zip(donor, recip)]
    answers = _answer_component_ids(eligible_rows)
    ordinary = paired_mean_bootstrap(values, seed=seed, n_resamples=n_resamples)
    schemes = {
        "donor_region": cluster_mean_bootstrap(values, donor, seed=seed, n_resamples=n_resamples),
        "recipient_region": cluster_mean_bootstrap(values, recip, seed=seed, n_resamples=n_resamples),
        "donor_recipient_region_interaction": cluster_mean_bootstrap(
            values, interaction, seed=seed, n_resamples=n_resamples
        ),
        "shared_answer_component": cluster_mean_bootstrap(
            values, answers, seed=seed, n_resamples=n_resamples
        ),
    }
    return {
        "ordinary_pair": ordinary,
        "cluster_bootstraps": schemes,
        "leave_one_donor_region_out": leave_one_cluster_out(values, donor),
        "leave_one_recipient_region_out": leave_one_cluster_out(values, recip),
        "effective_cluster_counts": {
            "donor_region": effective_cluster_count(Counter(donor).values()),
            "recipient_region": effective_cluster_count(Counter(recip).values()),
            "donor_recipient_region_interaction": effective_cluster_count(Counter(interaction).values()),
            "shared_answer_component": effective_cluster_count(Counter(answers).values()),
        },
        "limitations": [
            ("donor_recipient_region_interaction cells are descriptive only; crossed-region pairing "
            "forms a giant either-endpoint component and is not a valid multiway sampling unit."),
        ],
    }


def rate_cluster_sensitivity(eligible_rows: list[dict], *, seed: int = BOOTSTRAP_SEED, n_resamples: int = BOOTSTRAP_N):
    composed = [bool(r["composed_prefers_donor"]) for r in eligible_rows]
    direct = [bool(r["direct_prefers_donor"]) for r in eligible_rows]
    diffs = [float(c) - float(d) for c, d in zip(composed, direct)]
    ordinary = paired_rate_difference_bootstrap(composed, direct, seed=seed, n_resamples=n_resamples)
    donor = [geographic_region(r["pair"]["donor_id"]) for r in eligible_rows]
    recip = [geographic_region(r["pair"]["recipient_id"]) for r in eligible_rows]
    interaction = [f"{a}->{b}" for a, b in zip(donor, recip)]
    answers = _answer_component_ids(eligible_rows)
    schemes = {
        "donor_region": cluster_rate_difference_bootstrap(composed, direct, donor, seed=seed, n_resamples=n_resamples),
        "recipient_region": cluster_rate_difference_bootstrap(composed, direct, recip, seed=seed, n_resamples=n_resamples),
        "donor_recipient_region_interaction": cluster_rate_difference_bootstrap(
            composed, direct, interaction, seed=seed, n_resamples=n_resamples
        ),
        "shared_answer_component": cluster_rate_difference_bootstrap(
            composed, direct, answers, seed=seed, n_resamples=n_resamples
        ),
    }
    pair_var = float(np.var(diffs, ddof=1)) if len(diffs) > 1 else None

    def deff(stat):
        if pair_var is None or pair_var <= 0:
            return None
        lo, hi = stat["bootstrap_95"]
        se2 = ((hi - lo) / (2 * 1.96)) ** 2
        var_pair_mean = pair_var / len(diffs)
        if var_pair_mean <= 0:
            return None
        return float(se2 / var_pair_mean)

    return {
        "ordinary_pair": ordinary,
        "cluster_bootstraps": schemes,
        "design_effect_proxies": {k: deff(v) for k, v in schemes.items()},
        "effective_cluster_counts": {
            "donor_region": effective_cluster_count(Counter(donor).values()),
            "recipient_region": effective_cluster_count(Counter(recip).values()),
            "donor_recipient_region_interaction": effective_cluster_count(Counter(interaction).values()),
            "shared_answer_component": effective_cluster_count(Counter(answers).values()),
        },
        "leave_one_donor_region_out": leave_one_cluster_out(diffs, donor),
        "leave_one_recipient_region_out": leave_one_cluster_out(diffs, recip),
        "limitations": [
            "Interaction-cell bootstrap is descriptive only (giant crossed-region component).",
        ],
    }


def full_contrast_cluster_sensitivity(
    eligible_rows: list[dict], *, seed: int = BOOTSTRAP_SEED, n_resamples: int = BOOTSTRAP_N
):
    """Cluster/LOO sensitivity for causal contrasts, margin diff, and rate NI."""
    return {
        "within_c": _cluster_schemes_for_values(
            [r["within_c_gain"] for r in eligible_rows], eligible_rows, seed=seed, n_resamples=n_resamples
        ),
        "direct_primary": _cluster_schemes_for_values(
            [r["primary_direct"] for r in eligible_rows], eligible_rows, seed=seed, n_resamples=n_resamples
        ),
        "composed_primary": _cluster_schemes_for_values(
            [r["primary_composed"] for r in eligible_rows], eligible_rows, seed=seed, n_resamples=n_resamples
        ),
        "paired_diff": _cluster_schemes_for_values(
            [r["paired_diff"] for r in eligible_rows], eligible_rows, seed=seed, n_resamples=n_resamples
        ),
        "rate_difference": rate_cluster_sensitivity(eligible_rows, seed=seed, n_resamples=n_resamples),
        "notes": [
            "Primary decisions remain pair-level bootstrap gates.",
            "Do not upgrade a primary fail via cluster schemes.",
            "Qualify a primary pass as fragile if essential causal LB or rate-NI LB fails under donor/recipient/answer schemes.",
        ],
    }


def decide_sealed(eligible_rows: list[dict], *, n_pairs_total: int, n_attrition: int = 0) -> dict:
    """Apply frozen decision hierarchy. Does not mutate inputs."""
    n_elig = len(eligible_rows)
    attrition_rate = (n_attrition / n_elig) if n_elig else 1.0
    compromised = bool(n_elig > 0 and attrition_rate > ATTRITION_COMPROMISE)

    empty = {
        "n_pairs_total": n_pairs_total,
        "n_eligible": n_elig,
        "n_attrition": n_attrition,
        "attrition_rate": attrition_rate,
        "compromised": compromised,
        "within_c_pass": False,
        "direct_causal_pass": False,
        "composed_causal_pass": False,
        "rate_ni_pass": False,
        "margin_harm_excluded": False,
        "scientific_transitivity_success": False,
        "rate_ni_alone": False,
        "status": "inconclusive",
        "reasons": ["no_eligible_pairs"],
    }
    if n_elig == 0:
        return empty

    within = paired_mean_bootstrap(
        [r["within_c_gain"] for r in eligible_rows], seed=BOOTSTRAP_SEED, n_resamples=BOOTSTRAP_N
    )
    direct = paired_mean_bootstrap(
        [r["primary_direct"] for r in eligible_rows], seed=BOOTSTRAP_SEED, n_resamples=BOOTSTRAP_N
    )
    composed = paired_mean_bootstrap(
        [r["primary_composed"] for r in eligible_rows], seed=BOOTSTRAP_SEED, n_resamples=BOOTSTRAP_N
    )
    paired_diff = paired_mean_bootstrap(
        [r["paired_diff"] for r in eligible_rows], seed=BOOTSTRAP_SEED, n_resamples=BOOTSTRAP_N
    )
    rate = paired_rate_difference_bootstrap(
        [r["composed_prefers_donor"] for r in eligible_rows],
        [r["direct_prefers_donor"] for r in eligible_rows],
        seed=BOOTSTRAP_SEED,
        n_resamples=BOOTSTRAP_N,
    )
    cluster_full = full_contrast_cluster_sensitivity(eligible_rows)
    cluster = cluster_full["rate_difference"]

    within_pass = within["mean"] > 0 and within["bootstrap_95"][0] > 0
    direct_pass = direct["bootstrap_95"][0] > 0
    composed_pass = composed["bootstrap_95"][0] > 0
    rate_ni_pass = rate["one_sided_95_lb"] > -NI_MARGIN
    harm_excluded = paired_diff["bootstrap_95"][0] > -HARM_THRESHOLD_NATS

    reasons = []
    if compromised:
        reasons.append("attrition_exceeds_5pct")
    if n_elig < ELIGIBLE_FLOOR:
        reasons.append("eligible_below_planning_floor")
    if not within_pass:
        reasons.append("within_c_control_fail")
    if not direct_pass:
        reasons.append("direct_primary_lb_le_0")
    if not composed_pass:
        reasons.append("composed_primary_lb_le_0")

    conclusive_gates = within_pass and direct_pass and composed_pass and not compromised
    underpowered = n_elig < ELIGIBLE_FLOOR
    if underpowered:
        reasons.append("underpowered_for_rate_ni")

    if not conclusive_gates:
        status = "inconclusive"
    elif underpowered:
        status = "inconclusive_underpowered"
    elif rate_ni_pass:
        status = "pass"
    else:
        status = "ni_fail"
        reasons.append("rate_ni_lb_le_minus_margin")

    scientific = bool(
        status == "pass"
        and within_pass
        and direct_pass
        and composed_pass
        and rate_ni_pass
        and not compromised
        and not underpowered
    )

    def _essential_scheme_ok(contrast_block, *, lb_gt_0=False, ni=False):
        # Ignore interaction scheme for fragility of primary claims (descriptive only).
        keys = ("donor_region", "recipient_region", "shared_answer_component")
        out = {}
        for k in keys:
            lo = contrast_block["cluster_bootstraps"][k]["bootstrap_95"][0]
            if ni:
                out[k] = lo > -NI_MARGIN
            else:
                out[k] = lo > 0 if lb_gt_0 else True
        return out

    fragile_bits = {
        "within_c": _essential_scheme_ok(cluster_full["within_c"], lb_gt_0=True),
        "direct_primary": _essential_scheme_ok(cluster_full["direct_primary"], lb_gt_0=True),
        "composed_primary": _essential_scheme_ok(cluster_full["composed_primary"], lb_gt_0=True),
        "rate_ni": _essential_scheme_ok(cluster_full["rate_difference"], ni=True),
    }
    fragile = False
    if scientific or rate_ni_pass:
        fragile = any(not ok for block in fragile_bits.values() for ok in block.values())
        if fragile:
            reasons.append("cluster_robust_fragile")

    ratio = None
    if direct_pass and abs(direct["mean"]) > 1e-12:
        ratio = float(composed["mean"] / direct["mean"])

    def _slim_rate_cluster(cluster):
        return {
            "ordinary_pair": cluster["ordinary_pair"],
            "cluster_bootstraps": {
                k: {
                    "mean": v["mean"],
                    "bootstrap_95": v["bootstrap_95"],
                    "n_clusters": v["n_clusters"],
                    "lb_gt_minus_margin": v["bootstrap_95"][0] > -NI_MARGIN,
                }
                for k, v in cluster["cluster_bootstraps"].items()
            },
            "design_effect_proxies": cluster.get("design_effect_proxies"),
            "effective_cluster_counts": cluster["effective_cluster_counts"],
            "leave_one_donor_region_out_summary": _loo_summary(cluster["leave_one_donor_region_out"]),
            "leave_one_recipient_region_out_summary": _loo_summary(
                cluster["leave_one_recipient_region_out"]
            ),
            "limitations": cluster.get("limitations"),
        }

    def _slim_mean_cluster(block):
        return {
            "ordinary_pair": block["ordinary_pair"],
            "cluster_bootstraps": {
                k: {
                    "mean": v["mean"],
                    "bootstrap_95": v["bootstrap_95"],
                    "n_clusters": v["n_clusters"],
                    "lb_gt_0": v["bootstrap_95"][0] > 0,
                }
                for k, v in block["cluster_bootstraps"].items()
            },
            "leave_one_donor_region_out_summary": _loo_summary(block["leave_one_donor_region_out"]),
            "leave_one_recipient_region_out_summary": _loo_summary(
                block["leave_one_recipient_region_out"]
            ),
            "limitations": block.get("limitations"),
        }

    return {
        "n_pairs_total": n_pairs_total,
        "n_eligible": n_elig,
        "n_attrition": n_attrition,
        "attrition_rate": attrition_rate,
        "compromised": compromised,
        "within_c": within,
        "direct_primary": direct,
        "composed_primary": composed,
        "paired_diff": paired_diff,
        "rate_difference": rate,
        "cluster_sensitivity": {
            "rate_difference": _slim_rate_cluster(cluster),
            "within_c": _slim_mean_cluster(cluster_full["within_c"]),
            "direct_primary": _slim_mean_cluster(cluster_full["direct_primary"]),
            "composed_primary": _slim_mean_cluster(cluster_full["composed_primary"]),
            "paired_diff": _slim_mean_cluster(cluster_full["paired_diff"]),
            "notes": cluster_full["notes"],
        },
        "within_c_pass": within_pass,
        "direct_causal_pass": direct_pass,
        "composed_causal_pass": composed_pass,
        "rate_ni_pass": rate_ni_pass,
        "margin_harm_excluded": harm_excluded,
        "ratio_composed_over_direct": ratio,
        "scientific_transitivity_success": scientific,
        "rate_ni_alone": bool(rate_ni_pass and not scientific),
        "fragile_cluster_robustness": fragile,
        "fragile_bits": fragile_bits,
        "status": status,
        "reasons": reasons,
        "decision_hierarchy": [
            "1_within_c_lb_gt_0",
            "2_direct_primary_lb_gt_0",
            "3_composed_primary_lb_gt_0",
            "4_paired_rate_ni_one_sided_lb_gt_minus_0_10",
            "margin_harm_and_clusters_descriptive",
        ],
        "ci_conventions": {
            "causal_gates": "two-sided 95% percentile bootstrap (2.5%, 97.5%); pass if LB > 0",
            "rate_ni": "one-sided 95% LB = 5th percentile; pass if > -0.10",
            "rate_two_sided_reported": "bootstrap_95 uses 2.5%/97.5% for transparency",
        },
        "ni_margin": NI_MARGIN,
        "harm_threshold_nats": HARM_THRESHOLD_NATS,
        "eligible_floor": ELIGIBLE_FLOOR,
    }


def _loo_summary(rows):
    if not rows:
        return None
    means = [r["mean"] for r in rows]
    worst = min(rows, key=lambda r: r["mean"])
    return {
        "n_clusters": len(rows),
        "min_mean": min(means),
        "max_mean": max(means),
        "worst_omission": worst,
    }
