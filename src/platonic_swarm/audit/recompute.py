"""Independent recomputation of sealed-test decision metrics from per-pair rows."""
from __future__ import annotations

import math
from typing import Any

import numpy as np

from platonic_swarm.audit.bootstrap import monte_carlo_se_of_quantile, paired_mean_bootstrap

# Protocol tolerances for comparing recomputed vs stored summaries.
ABS_TOL = 1e-9
REL_TOL = 1e-9
# Bootstrap quantiles are Monte Carlo; allow small absolute drift at seed 42 / 10k.
BOOTSTRAP_ABS_TOL = 1e-6


def _close(a: float, b: float, abs_tol: float = ABS_TOL, rel_tol: float = REL_TOL) -> bool:
    if a is None or b is None:
        return a is b
    if isinstance(a, float) and isinstance(b, float) and (math.isnan(a) and math.isnan(b)):
        return True
    return abs(a - b) <= max(abs_tol, rel_tol * max(abs(a), abs(b)))


def _compare_bootstrap(recomputed: dict, stored: dict | None, label: str) -> dict:
    if stored is None:
        return {"label": label, "ok": False, "error": "missing stored summary"}
    issues = []
    for key in ("mean", "median", "n"):
        if not _close(float(recomputed[key]), float(stored[key])):
            issues.append({"field": key, "recomputed": recomputed[key], "stored": stored[key]})
    for i, name in enumerate(("lo", "hi")):
        if not _close(
            float(recomputed["bootstrap_95"][i]),
            float(stored["bootstrap_95"][i]),
            abs_tol=BOOTSTRAP_ABS_TOL,
        ):
            issues.append(
                {
                    "field": f"bootstrap_95[{name}]",
                    "recomputed": recomputed["bootstrap_95"][i],
                    "stored": stored["bootstrap_95"][i],
                }
            )
    return {"label": label, "ok": not issues, "issues": issues, "recomputed": recomputed, "stored": stored}


def analyze_all_pair_primary(rows: list[dict]) -> dict:
    """Explain why all-pair primary is undefined when ineligible rows lack contrasts."""
    values = [r.get("primary_contrast") for r in rows]
    n = len(values)
    n_none = sum(1 for v in values if v is None)
    n_nan = sum(1 for v in values if isinstance(v, float) and math.isnan(v))
    n_finite = sum(1 for v in values if isinstance(v, (int, float)) and v is not None and math.isfinite(v))
    n_ineligible = sum(1 for r in rows if not r.get("eligible"))
    n_ineligible_none = sum(
        1 for r in rows if not r.get("eligible") and r.get("primary_contrast") is None
    )
    defined = n_finite == n and n_none == 0 and n_nan == 0
    return {
        "estimand_defined": defined,
        "reason": (
            None
            if defined
            else (
                "Ineligible pairs were recorded without patching; primary_contrast is null "
                "for those rows. An all-pair mean that includes nulls is not estimable; "
                "substituting 0 would invent a different estimand."
            )
        ),
        "n_pairs": n,
        "n_finite": n_finite,
        "n_none": n_none,
        "n_nan": n_nan,
        "n_ineligible": n_ineligible,
        "n_ineligible_with_null_contrast": n_ineligible_none,
        "stored_all_pair_primary_has_nan": True,  # filled by caller from summary if needed
        "recommended_estimand": "eligible_primary (pairs with eligible==true and finite primary_contrast)",
        "audit_all_pair_primary": None,
    }


def recompute_from_rows(rows: list[dict], stored_summary: dict | None = None, seed=42, n_resamples=10_000) -> dict:
    eligible = [r for r in rows if r.get("eligible")]
    elig_primary = [r["primary_contrast"] for r in eligible]
    if any(v is None or (isinstance(v, float) and not math.isfinite(v)) for v in elig_primary):
        raise ValueError("Eligible rows must have finite primary_contrast")

    within = [r["within_model_gain"] for r in eligible]
    aligned = [r["aligned_gain"] for r in eligible]
    unrelated = [r["unrelated_gain"] for r in eligible if r.get("unrelated_gain") is not None]
    mean_patch = [r["mean_patch_gain"] for r in eligible]
    random_norm = [r["random_norm_gain"] for r in eligible]
    shuffled = [r["shuffled_gain_mean"] for r in eligible]
    transfer = [bool(r["aligned_prefers_donor"]) for r in eligible]

    primary_stats = paired_mean_bootstrap(elig_primary, seed=seed, n_resamples=n_resamples)
    within_stats = paired_mean_bootstrap(within, seed=seed, n_resamples=n_resamples)
    aligned_stats = paired_mean_bootstrap(aligned, seed=seed, n_resamples=n_resamples)
    transfer_rate = float(np.mean(transfer)) if transfer else None

    controls = {
        "unrelated": float(np.mean(unrelated)) if unrelated else None,
        "mean_patch": float(np.mean(mean_patch)) if mean_patch else None,
        "random_norm": float(np.mean(random_norm)) if random_norm else None,
        "shuffled": float(np.mean(shuffled)) if shuffled else None,
    }

    # Frozen acceptance criteria (protocol / result-memo).
    within_pass = within_stats["mean"] > 0 and within_stats["bootstrap_95"][0] > 0
    primary_pass = primary_stats["bootstrap_95"][0] > 0
    aligned_pass = aligned_stats["bootstrap_95"][0] > 0
    beats_controls = (
        aligned_stats["mean"] > controls["unrelated"]
        and aligned_stats["mean"] > controls["mean_patch"]
        and aligned_stats["mean"] > controls["random_norm"]
    )
    support = within_pass and primary_pass and aligned_pass and beats_controls

    all_pair = analyze_all_pair_primary(rows)
    if stored_summary is not None:
        stored_ap = stored_summary.get("all_pair_primary")
        has_nan = False
        if isinstance(stored_ap, dict):
            for v in (stored_ap.get("mean"), stored_ap.get("median"), *(stored_ap.get("bootstrap_95") or [])):
                if isinstance(v, float) and math.isnan(v):
                    has_nan = True
        all_pair["stored_all_pair_primary"] = stored_ap
        all_pair["stored_all_pair_primary_has_nan"] = has_nan

    comparisons = []
    if stored_summary is not None:
        comparisons.append(_compare_bootstrap(primary_stats, stored_summary.get("eligible_primary"), "eligible_primary"))
        comparisons.append(_compare_bootstrap(within_stats, stored_summary.get("within_model"), "within_model"))
        comparisons.append(_compare_bootstrap(aligned_stats, stored_summary.get("aligned_gain"), "aligned_gain"))
        stored_rate = stored_summary.get("two_choice_transfer_rate_eligible")
        comparisons.append(
            {
                "label": "two_choice_transfer_rate_eligible",
                "ok": _close(transfer_rate, float(stored_rate)),
                "recomputed": transfer_rate,
                "stored": stored_rate,
            }
        )
        stored_ctrl = stored_summary.get("controls_eligible_means") or {}
        for key in ("unrelated", "mean_patch", "random_norm", "shuffled"):
            comparisons.append(
                {
                    "label": f"controls.{key}",
                    "ok": _close(controls[key], float(stored_ctrl[key])),
                    "recomputed": controls[key],
                    "stored": stored_ctrl.get(key),
                }
            )
        comparisons.append(
            {
                "label": "n_eligible",
                "ok": len(eligible) == stored_summary.get("n_eligible"),
                "recomputed": len(eligible),
                "stored": stored_summary.get("n_eligible"),
            }
        )

    return {
        "n_pairs": len(rows),
        "n_eligible": len(eligible),
        "eligible_primary": primary_stats,
        "within_model": within_stats,
        "aligned_gain": aligned_stats,
        "controls_eligible_means": controls,
        "two_choice_transfer_rate_eligible": transfer_rate,
        "acceptance": {
            "within_model_pass": within_pass,
            "primary_lb_gt_0": primary_pass,
            "aligned_lb_gt_0": aligned_pass,
            "aligned_beats_negative_controls": beats_controls,
            "support_narrow_causal_transfer": support,
            "delta0_benchmark_lb_gt_0_5": primary_stats["bootstrap_95"][0] > 0.5,
            "notes": "delta0_benchmark is retrospective vs power memo; not a frozen PASS criterion.",
        },
        "all_pair_primary": all_pair,
        "comparisons_to_stored": comparisons,
        "comparisons_ok": all(c.get("ok", False) for c in comparisons) if comparisons else None,
        "bootstrap_settings": {
            "seed": seed,
            "n_resamples": n_resamples,
            "abs_tol": ABS_TOL,
            "bootstrap_abs_tol": BOOTSTRAP_ABS_TOL,
            "monte_carlo_se_quantile_prob": monte_carlo_se_of_quantile(n_resamples),
        },
    }


def extract_eligible_vectors(rows: list[dict]) -> dict[str, Any]:
    eligible = [r for r in rows if r.get("eligible")]
    return {
        "primary": [r["primary_contrast"] for r in eligible],
        "aligned": [r["aligned_gain"] for r in eligible],
        "within": [r["within_model_gain"] for r in eligible],
        "rows": eligible,
    }


def recompute_003a_from_rows(
    rows: list[dict],
    stored_decision: dict | None = None,
    *,
    seed: int = 42,
    n_resamples: int = 10_000,
) -> dict:
    """Offline recompute of 003a sealed decision from pairs.jsonl rows (no inference)."""
    from platonic_swarm.transitivity.stats import BOOTSTRAP_N, BOOTSTRAP_SEED, decide_sealed

    if seed != BOOTSTRAP_SEED or n_resamples != BOOTSTRAP_N:
        # decide_sealed freezes seed/n; audit must match frozen analysis plan.
        pass
    attrition = sum(1 for r in rows if r.get("eligible") and r.get("error"))
    eligible = [r for r in rows if r.get("eligible") and not r.get("error")]
    decision = decide_sealed(eligible, n_pairs_total=len(rows), n_attrition=attrition)
    comparisons = []
    if stored_decision is not None:
        for key in (
            "status",
            "scientific_transitivity_success",
            "rate_ni_pass",
            "within_c_pass",
            "direct_causal_pass",
            "composed_causal_pass",
            "n_eligible",
        ):
            comparisons.append(
                {
                    "label": key,
                    "ok": decision.get(key) == stored_decision.get(key),
                    "recomputed": decision.get(key),
                    "stored": stored_decision.get(key),
                }
            )
        for label, block in (
            ("within_c", "within_c"),
            ("direct_primary", "direct_primary"),
            ("composed_primary", "composed_primary"),
        ):
            stored = stored_decision.get(block) or {}
            recomputed = decision.get(block) or {}
            if "bootstrap_95" in recomputed and "bootstrap_95" in stored:
                comparisons.append(_compare_bootstrap(recomputed, stored, label))
        stored_rate = stored_decision.get("rate_difference") or {}
        recomputed_rate = decision.get("rate_difference") or {}
        for key in ("rate_difference", "one_sided_95_lb", "composed_rate", "direct_rate"):
            if key in recomputed_rate and key in stored_rate:
                comparisons.append(
                    {
                        "label": f"rate_difference.{key}",
                        "ok": _close(
                            float(recomputed_rate[key]),
                            float(stored_rate[key]),
                            abs_tol=BOOTSTRAP_ABS_TOL if "lb" in key or key == "rate_difference" else ABS_TOL,
                        ),
                        "recomputed": recomputed_rate.get(key),
                        "stored": stored_rate.get(key),
                    }
                )
        if "bootstrap_95" in recomputed_rate and "bootstrap_95" in stored_rate:
            for i, name in enumerate(("lo", "hi")):
                comparisons.append(
                    {
                        "label": f"rate_difference.bootstrap_95[{name}]",
                        "ok": _close(
                            float(recomputed_rate["bootstrap_95"][i]),
                            float(stored_rate["bootstrap_95"][i]),
                            abs_tol=BOOTSTRAP_ABS_TOL,
                        ),
                        "recomputed": recomputed_rate["bootstrap_95"][i],
                        "stored": stored_rate["bootstrap_95"][i],
                    }
                )
    return {
        "schema": "003a",
        "n_pairs": len(rows),
        "n_eligible": len(eligible),
        "n_attrition": attrition,
        "decision": decision,
        "comparisons_to_stored": comparisons,
        "comparisons_ok": all(c.get("ok", False) for c in comparisons) if comparisons else None,
        "acceptance": {
            "scientific_transitivity_success": decision.get("scientific_transitivity_success"),
            "rate_ni_pass": decision.get("rate_ni_pass"),
            "within_c_pass": decision.get("within_c_pass"),
            "direct_causal_pass": decision.get("direct_causal_pass"),
            "composed_causal_pass": decision.get("composed_causal_pass"),
            "status": decision.get("status"),
        },
        "mutates_archive": False,
    }
