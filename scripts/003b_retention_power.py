"""Power / capacity scenarios for 003b 90% retention gate."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

ROOT = Path.cwd()
OUT_JSON = ROOT / "experiments/003b/power_retention_scenarios.json"

# Planning inputs (002 sealed primary ~1.39 nats; SD proxied from CI width)
# CI half-width ~0.13 on n=3769 → SE≈0.066 → SD≈4.05 (very rough).
# Use conservative paired SDs for retention surplus under scenarios.


def n_for_power(delta, sd, power=0.9, alpha=0.05):
    """Normal paired test; two-sided alpha; z approximation."""
    if delta <= 0 or sd <= 0:
        return math.inf
    z_a = 1.959963984540054  # ~N^{-1}(1-alpha/2)
    z_b = 1.2815515655446004  # ~N^{-1}(power)
    return math.ceil(((z_a + z_b) * sd / delta) ** 2)


def main():
    # Retention surplus mean under true retention r: E[c - 0.9 f] = (r-0.9) E[f]
    # when c ≈ r * f. If true r=1.0 and E[f]=1.39, surplus mean ≈ 0.139.
    full_means = [1.39, 0.8, 0.4, 0.17]  # 002 sealed; optimistic mid; weak; 003a-scale
    true_retentions = [1.0, 0.95, 0.92]
    sds = [1.0, 2.0, 3.5, 5.0]
    scenarios = []
    for fm in full_means:
        for tr in true_retentions:
            surplus = (tr - 0.9) * fm
            for sd in sds:
                n90 = n_for_power(surplus, sd, power=0.9)
                n80 = n_for_power(surplus, sd, power=0.8)
                scenarios.append(
                    {
                        "full_mean": fm,
                        "true_retention": tr,
                        "surplus_mean": surplus,
                        "sd_surplus": sd,
                        "n_eligible_90": n90 if math.isfinite(n90) else None,
                        "n_eligible_80": n80 if math.isfinite(n80) else None,
                    }
                )

    # Design-effect / eligibility translation
    elig_rates = [0.9, 0.7, 0.5]
    de_list = [1.0, 1.5, 2.5]
    translations = []
    # Recommended planning cell: full_mean=0.8, true_r=0.95, sd=2.0 → surplus=0.04
    # But that is hard. Preferred optimistic: full=1.39, r=1.0, sd=2 → surplus=0.139
    focal = next(
        s
        for s in scenarios
        if s["full_mean"] == 1.39 and s["true_retention"] == 1.0 and s["sd_surplus"] == 2.0
    )
    conservative = next(
        s
        for s in scenarios
        if s["full_mean"] == 0.8 and s["true_retention"] == 0.95 and s["sd_surplus"] == 3.5
    )
    for label, cell in (("recommended", focal), ("conservative", conservative)):
        for er in elig_rates:
            for de in de_list:
                n_elig = cell["n_eligible_90"]
                if n_elig is None:
                    continue
                n_pairs = math.ceil(n_elig * de / er)
                # entities ≈ 2 * pairs / split_frac_test with 20% test, plus cal/dev
                # rough: total entities ~ pairs_test / 0.2 * 2 (donor+recip) but pairs share pool:
                # max pairs ≈ floor(n_split/2); n_test_entities ≈ 2 * n_pairs
                n_test_ent = 2 * n_pairs
                n_total_ent = math.ceil(n_test_ent / 0.2)
                translations.append(
                    {
                        "label": label,
                        "eligibility": er,
                        "design_effect": de,
                        "n_eligible": n_elig,
                        "n_test_pairs": n_pairs,
                        "approx_total_entities": n_total_ent,
                        "cell": cell,
                    }
                )

    # Monte Carlo quick check of bootstrap gate under null surplus=0
    rng = np.random.default_rng(42)
    mc = []
    for n in (50, 100, 200, 400):
        rejects = 0
        trials = 200
        for _ in range(trials):
            full = 1.39 + 2.0 * rng.normal(size=n)
            # exact 90% retention → surplus mean 0
            comp = 0.9 * full + 0.01 * rng.normal(size=n)
            surplus = comp - 0.9 * full
            boots = rng.choice(surplus, size=(2000, n), replace=True).mean(axis=1)
            lb = np.quantile(boots, 0.025)
            if lb > 0:
                rejects += 1
        mc.append({"n": n, "false_pass_rate_approx": rejects / trials, "trials": trials})

    out = {
        "gate": "LB(compressed - 0.9*full) > 0; also full LB>0 and compressed LB>0",
        "scenarios": scenarios,
        "translations": translations,
        "monte_carlo_size_nullish": mc,
        "recommendations": {
            "planning_eligible_recommended": focal["n_eligible_90"],
            "planning_eligible_conservative": conservative["n_eligible_90"],
            "notes": [
                "90% retention is a tight gate when true retention is only slightly above 0.9.",
                "Small full-map effects (003a-scale ~0.17) make surplus tiny; prefer 002-scale effects.",
                "If curated capacity << conservative need, designate study exploratory before real runs.",
            ],
        },
    }
    OUT_JSON.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out["recommendations"], indent=2))
    print("wrote", OUT_JSON)


if __name__ == "__main__":
    main()
