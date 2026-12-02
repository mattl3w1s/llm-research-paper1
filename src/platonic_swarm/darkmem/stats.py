"""003c recovery gates, decision taxonomy, and cluster/small-sample sensitivity."""
from __future__ import annotations

import math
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

BOOTSTRAP_N = 10_000
BOOTSTRAP_SEED = 42
MIN_RECOVERY_CONTRAST = 0.05
MANDATORY_NEGATIVE_CONTROLS = ("shuffled", "unrelated", "norm_matched")
CI_NOTE = (
    "Primary gates use two-sided 95% percentile bootstrap LB (2.5th percentile). "
    "This is distinct from a one-sided α=0.05 LB (5th percentile). "
    "Small-sample paired-binary sensitivity is reported separately."
)


def recovery_rate(recovered_flags: list[bool] | np.ndarray) -> float:
    arr = np.asarray(recovered_flags, dtype=float)
    if len(arr) == 0:
        return float("nan")
    return float(arr.mean())


def _validate_flags(name, values, n_expected: int | None = None):
    arr = np.asarray(values, dtype=float)
    if n_expected is not None and len(arr) != n_expected:
        raise ValueError(f"{name}: length {len(arr)} != expected {n_expected}")
    if not np.isfinite(arr).all():
        raise ValueError(f"{name}: nonfinite values")
    if not set(np.unique(arr)).issubset({0.0, 1.0}):
        raise ValueError(f"{name}: expected 0/1 recovery flags")
    return arr


def union_negative_flags(*control_flag_arrays: np.ndarray) -> np.ndarray:
    """Per-fact OR/union of recovery events across negative controls."""
    if not control_flag_arrays:
        raise ValueError("No negative controls for union")
    out = np.zeros_like(control_flag_arrays[0], dtype=float)
    for arr in control_flag_arrays:
        out = np.maximum(out, arr)
    return out


def _region_clusters(eligible_rows: list[dict] | None) -> list[str] | None:
    if not eligible_rows:
        return None
    clusters = []
    for row in eligible_rows:
        ent = row.get("entity") or row.get("fact") or {}
        cls = ent.get("class") or row.get("class") or row.get("entity_id") or "unknown"
        # Prefer entity_id for geographic_region when class missing
        if "entity_id" in row and not (ent.get("class") or row.get("class")):
            clusters.append(geographic_region(str(row["entity_id"])))
        else:
            eid = str(ent.get("id") or row.get("entity_id") or cls)
            if str(cls).startswith("wikidata_"):
                clusters.append(geographic_region(str(cls) if ":" not in str(cls) else eid))
            else:
                clusters.append(geographic_region(eid if ":" in eid else str(cls)))
    return clusters


def _answer_clusters(eligible_rows: list[dict] | None) -> list[str] | None:
    if not eligible_rows:
        return None
    out = []
    for row in eligible_rows:
        ans = row.get("answer") or (row.get("entity") or {}).get("answer") or "unknown"
        out.append(str(ans).casefold())
    return out


def wilson_interval(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score interval for a binomial proportion (small-sample aid)."""
    if n <= 0:
        return (float("nan"), float("nan"))
    phat = k / n
    denom = 1.0 + z * z / n
    center = (phat + z * z / (2 * n)) / denom
    half = (z / denom) * math.sqrt(phat * (1 - phat) / n + z * z / (4 * n * n))
    return (max(0.0, center - half), min(1.0, center + half))


def paired_binary_contrast_sensitivity(
    aligned: np.ndarray,
    union_neg: np.ndarray,
    *,
    min_contrast: float = MIN_RECOVERY_CONTRAST,
) -> dict:
    """Exact/conservative sensitivity for sparse paired binary D = I_A − I_U.

    Uses discordant counts (b = aligned-only, c = union-only) with a Clopper-Pearson
    style bound on p_b among discordant pairs, mapped to a contrast interval.
    When there are no discordant events, reports boundary collapse explicitly.
    """
    a = aligned.astype(bool)
    u = union_neg.astype(bool)
    b = int(np.sum(a & ~u))  # aligned recovers, union does not
    c = int(np.sum(~a & u))  # union recovers, aligned does not
    n = len(a)
    delta = float(a.mean() - u.mean()) if n else float("nan")
    discordant = b + c
    if discordant == 0:
        return {
            "method": "discordant_exact_mapped",
            "n": n,
            "b_aligned_only": b,
            "c_union_only": c,
            "discordant": 0,
            "delta": delta,
            "lb": 0.0 if delta == 0 else delta,
            "ub": 0.0 if delta == 0 else delta,
            "boundary_collapse": True,
            "note": "No discordant pairs; percentile bootstrap may collapse at boundary.",
            "passes_min_contrast_lb": bool(delta > min_contrast),
        }
    # Clopper-Pearson for P(aligned-only | discordant) via beta quantiles
    # Lower 2.5% for p_b: Beta^{-1}(0.025; b, c+1) when b>0 else 0
    from scipy.stats import beta

    if b == 0:
        p_lo, p_hi = 0.0, float(beta.ppf(0.975, 1, c))
    elif c == 0:
        p_lo, p_hi = float(beta.ppf(0.025, b, 1)), 1.0
    else:
        p_lo = float(beta.ppf(0.025, b, c + 1))
        p_hi = float(beta.ppf(0.975, b + 1, c))
    # D = ((b-c)/n) = (2p_b - 1) * (discordant/n)
    frac = discordant / n
    d_lo = (2 * p_lo - 1) * frac
    d_hi = (2 * p_hi - 1) * frac
    return {
        "method": "discordant_exact_mapped",
        "n": n,
        "b_aligned_only": b,
        "c_union_only": c,
        "discordant": discordant,
        "delta": delta,
        "p_aligned_given_discordant_95": [p_lo, p_hi],
        "lb": float(d_lo),
        "ub": float(d_hi),
        "boundary_collapse": False,
        "passes_min_contrast_lb": bool(d_lo > min_contrast),
    }


def decide_recovery(
    *,
    aligned_recovered: list[bool] | np.ndarray,
    shuffled_recovered: list[bool] | np.ndarray | None = None,
    unrelated_recovered: list[bool] | np.ndarray | None = None,
    norm_matched_recovered: list[bool] | np.ndarray | None = None,
    identity_recovered: list[bool] | np.ndarray | None = None,
    within_alt_recovered: list[bool] | np.ndarray | None = None,
    margin_gains: list[float] | np.ndarray | None = None,
    eligible_rows: list[dict] | None = None,
    min_contrast: float = MIN_RECOVERY_CONTRAST,
    seed: int = BOOTSTRAP_SEED,
    n_resamples: int = BOOTSTRAP_N,
    claim_mode: str = "exploratory",
    n_shuffled_seeds: int | None = None,
) -> dict:
    """Primary 003c decision on locked eligible dark-memory facts.

    Mandatory controls: shuffled, unrelated, norm_matched, and identity.
    Missing any => inconclusive (never pass).

    Primary negative comparator: per-fact OR/union of negative recovery events.
    Identity mean rate must be *strictly* less than aligned mean rate (no epsilon).
    Fragile if cluster contrast LB <= min_contrast or n_eff < 5.
    Exploratory claim_mode never yields confirmatory_success.
    """
    if claim_mode not in {"exploratory", "confirmatory"}:
        raise ValueError("claim_mode must be exploratory or confirmatory")

    aligned = _validate_flags("aligned", aligned_recovered)
    n = len(aligned)
    if n == 0:
        return {
            "status": "inconclusive",
            "scientific_recovery_success": False,
            "confirmatory_success": False,
            "reason": "empty_eligible",
            "ci_note": CI_NOTE,
            "claim_mode": claim_mode,
            "n_eligible": 0,
        }

    required = {
        "shuffled": shuffled_recovered,
        "unrelated": unrelated_recovered,
        "norm_matched": norm_matched_recovered,
        "identity": identity_recovered,
    }
    missing = [k for k, v in required.items() if v is None]
    if missing:
        return {
            "status": "inconclusive",
            "scientific_recovery_success": False,
            "confirmatory_success": False,
            "reason": "missing_mandatory_controls",
            "missing_controls": missing,
            "ci_note": CI_NOTE,
            "claim_mode": claim_mode,
            "n_eligible": n,
            "aligned_rate": float(aligned.mean()),
        }

    def rate_boot(flags, boot_seed=seed):
        return paired_mean_bootstrap(
            np.asarray(flags, dtype=float),
            n_resamples=n_resamples,
            seed=boot_seed,
        )

    def lb(boot: dict) -> float:
        return float(boot["bootstrap_95"][0])

    aligned_boot = rate_boot(aligned)
    negatives = {
        "shuffled": _validate_flags("shuffled", shuffled_recovered, n_expected=n),
        "unrelated": _validate_flags("unrelated", unrelated_recovered, n_expected=n),
        "norm_matched": _validate_flags("norm_matched", norm_matched_recovered, n_expected=n),
    }
    union_neg = union_negative_flags(
        negatives["shuffled"], negatives["unrelated"], negatives["norm_matched"]
    )
    contrast = aligned - union_neg
    contrast_boot = paired_mean_bootstrap(contrast, n_resamples=n_resamples, seed=seed + 1)

    ident = _validate_flags("identity", identity_recovered, n_expected=n)
    identity_boot = rate_boot(ident, boot_seed=seed + 7)
    # Strict inequality: identity equal to aligned is NOT a pass
    identity_ok = float(identity_boot["mean"]) < float(aligned_boot["mean"])

    within_boot = None
    if within_alt_recovered is not None:
        within = _validate_flags("within_alt", within_alt_recovered, n_expected=n)
        within_boot = rate_boot(within, boot_seed=seed + 8)

    margin_boot = None
    if margin_gains is not None:
        mg = np.asarray(margin_gains, dtype=float)
        if len(mg) != n or not np.isfinite(mg).all():
            raise ValueError("margin_gains length/finite mismatch")
        margin_boot = paired_mean_bootstrap(mg, n_resamples=n_resamples, seed=seed + 2)

    small = paired_binary_contrast_sensitivity(aligned, union_neg, min_contrast=min_contrast)

    # Region / answer cluster sensitivity on the *same* 0.05 gate
    clusters = _region_clusters(eligible_rows)
    answer_ids = _answer_clusters(eligible_rows)
    fragile = False
    cluster_report: dict = {"impossible": clusters is None or (clusters is not None and len(clusters) != n)}
    if clusters is not None and len(clusters) == n:
        region_to_nodes: dict[str, list[int]] = defaultdict(list)
        for i, c in enumerate(clusters):
            region_to_nodes[c].append(i)
        comps = connected_components(region_to_nodes)
        n_eff = effective_cluster_count(list(Counter(clusters).values()))
        leave = leave_one_cluster_out(contrast, clusters)
        cl_boot = cluster_mean_bootstrap(
            contrast, clusters, n_resamples=n_resamples, seed=seed + 3
        )
        fragile = bool(lb(cl_boot) <= float(min_contrast)) or bool(n_eff < 5)
        cluster_report = {
            "impossible": False,
            "n_clusters": len(set(clusters)),
            "n_eff": n_eff,
            "components": len(comps),
            "cluster_boot": cl_boot,
            "leave_one_cluster_out": leave,
            "gate": "lb_le_min_contrast_or_n_eff_lt_5",
            "min_contrast": float(min_contrast),
        }
    else:
        fragile = True
        cluster_report = {
            "impossible": True,
            "note": "Region sensitivity impossible without aligned eligible_rows identities.",
        }

    answer_report = None
    if answer_ids is not None and len(answer_ids) == n:
        ans_boot = cluster_mean_bootstrap(
            contrast, answer_ids, n_resamples=n_resamples, seed=seed + 4
        )
        ans_eff = effective_cluster_count(list(Counter(answer_ids).values()))
        answer_report = {
            "n_unique_answers": len(set(answer_ids)),
            "n_eff": ans_eff,
            "cluster_boot": ans_boot,
            "leave_one_out": leave_one_cluster_out(contrast, answer_ids),
            "fragile": bool(lb(ans_boot) <= float(min_contrast)) or bool(ans_eff < 5),
        }
        fragile = fragile or bool(answer_report["fragile"])

    scientific = (
        lb(aligned_boot) > 0
        and lb(contrast_boot) > float(min_contrast)
        and identity_ok
    )
    if not scientific:
        if lb(aligned_boot) <= 0 or lb(contrast_boot) <= 0:
            status = "fail_null_controls"
        elif lb(contrast_boot) <= float(min_contrast):
            status = "fail_min_effect"
        elif not identity_ok:
            status = "fail_identity_sanity"
        else:
            status = "fail_null_controls"
    else:
        status = "pass_cluster_fragile" if fragile else "pass"

    confirmatory = bool(
        claim_mode == "confirmatory" and scientific and status == "pass"
    )
    if claim_mode == "exploratory":
        confirmatory = False

    return {
        "status": status,
        "scientific_recovery_success": bool(scientific),
        "confirmatory_success": confirmatory,
        "claim_mode": claim_mode,
        "n_eligible": n,
        "min_recovery_contrast": float(min_contrast),
        "aligned_rate": float(aligned.mean()),
        "aligned_boot": aligned_boot,
        "union_negative_rate": float(union_neg.mean()),
        "contrast_mean": float(contrast.mean()),
        "contrast_boot": contrast_boot,
        "negative_rates": {k: float(v.mean()) for k, v in negatives.items()},
        "negative_comparator": "per_fact_union_or",
        "n_shuffled_seeds": n_shuffled_seeds,
        "identity_boot": identity_boot,
        "identity_ok": identity_ok,
        "within_alt_boot": within_boot,
        "margin_boot": margin_boot,
        "cluster": cluster_report,
        "answer_cluster": answer_report,
        "small_sample": small,
        "fragile": fragile,
        "ci_note": CI_NOTE,
        "wilson_aligned": wilson_interval(int(aligned.sum()), n),
        "wilson_union": wilson_interval(int(union_neg.sum()), n),
    }


def attrition_table(bucket_counts: dict[str, int]) -> dict:
    total = sum(bucket_counts.values())
    return {
        "total_screened": total,
        "counts": dict(bucket_counts),
        "fractions": {
            k: (v / total if total else float("nan")) for k, v in bucket_counts.items()
        },
    }


def power_scenarios(
    *,
    n_eligible: int,
    baseline_control_rate: float = 0.02,
    target_aligned_rate: float = 0.18,
    min_contrast: float = MIN_RECOVERY_CONTRAST,
    p_discordant: float | None = None,
    n_sim: int = 5000,
    seed: int = 0,
) -> dict:
    """Power for gate LB(Δ) > min_contrast on paired binary D = I_A − I_U.

    Analytic SE uses Var(D) = p_discordant − Δ² with effect (Δ − min_contrast).
    Small-n Monte Carlo approximates the two-sided 95% percentile bootstrap LB gate.
    """
    delta = float(target_aligned_rate - baseline_control_rate)
    # Feasible discordant mass: at least |Δ|, at most min(pA+pU, 2-pA-pU) approx
    p_a = float(target_aligned_rate)
    p_u = float(baseline_control_rate)
    # Joint: maximize independence-like discordance subject to margins
    # Under independence: P(A=1,U=0)=p_a(1-p_u), P(A=0,U=1)=(1-p_a)p_u
    p_disc_ind = p_a * (1 - p_u) + (1 - p_a) * p_u
    p_disc = float(p_discordant) if p_discordant is not None else p_disc_ind
    p_disc = max(p_disc, abs(delta), 1e-9)
    var = max(p_disc - delta * delta, 1e-12)
    se = math.sqrt(var / max(n_eligible, 1))
    effect_above_margin = delta - float(min_contrast)
    z_margin = effect_above_margin / se if se > 0 else float("inf")

    # Monte Carlo: draw paired indicators with target margins via independent Bernoullis
    # (conservative for discordance near independence)
    rng = np.random.default_rng(seed)
    n = max(int(n_eligible), 1)
    passes = 0
    for _ in range(n_sim):
        a = rng.random(n) < p_a
        u = rng.random(n) < p_u
        d = a.astype(float) - u.astype(float)
        # Cheap percentile LB using 399 resamples inside sim would be slow; use normal approx
        # of mean with bootstrap-of-mean surrogate: mean - 1.96*sd/sqrt(n)
        sd = float(d.std(ddof=1)) if n > 1 else 0.0
        lb_approx = float(d.mean() - 1.96 * sd / math.sqrt(n))
        if lb_approx > float(min_contrast):
            passes += 1
    power_sim = passes / n_sim

    return {
        "n_eligible": n_eligible,
        "baseline_control_rate": baseline_control_rate,
        "target_aligned_rate": target_aligned_rate,
        "delta": delta,
        "min_contrast": float(min_contrast),
        "effect_above_margin": effect_above_margin,
        "p_discordant": p_disc,
        "var_d": var,
        "se": se,
        "approx_z_above_margin": float(z_margin),
        "detect_margin_approx": bool(z_margin > 1.96),
        "power_sim_lb_gt_min": float(power_sim),
        "n_sim": n_sim,
        "gate": "bootstrap_or_normal_approx_lb(delta) > min_contrast",
        "target_power": 0.90,
        "meets_90_power_sim": bool(power_sim >= 0.90),
        "note": (
            "Targets LB(Δ)>min_contrast, not mere positivity. "
            "Exploratory claim mode retained when power unmet; do not expand sample here."
        ),
    }
