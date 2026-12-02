"""Paired two-choice rate noninferiority sample-size scenarios for 003a."""
from __future__ import annotations

import json
import math
from pathlib import Path


def n_eligible_paired_rate_ni(
    *,
    margin: float,
    pi_discordant: float,
    mean_diff_under_alt: float = 0.0,
    alpha: float = 0.05,
    power: float = 0.90,
    one_sided: bool = True,
) -> float:
    """Normal approximation for NI on paired rate difference μ = p_composed - p_direct.

    H0: μ <= -margin  vs  H1: μ = mean_diff_under_alt (typically 0).
    Pair-level variance under equal-rate discordance: σ² ≈ π_discordant - μ².
    """
    if not 0 < pi_discordant <= 1:
        raise ValueError("pi_discordant must be in (0,1]")
    z_a = 1.6448536269514722 if one_sided else 1.959963984540054
    # power quantile
    from statistics import NormalDist

    z_b = NormalDist().inv_cdf(power)
    mu0 = -margin
    mu1 = mean_diff_under_alt
    # variance at boundary / alt: use discordant model with μ at each hypothesis
    var0 = max(pi_discordant - mu0**2, 1e-8)
    var1 = max(pi_discordant - mu1**2, 1e-8)
    # pooled-ish: use larger σ for conservatism
    sigma = math.sqrt(max(var0, var1))
    return ((z_a * math.sqrt(var0) + z_b * sigma) / (mu1 - mu0)) ** 2


def main():
    margin = 0.10
    scenarios = []
    for power in (0.80, 0.90):
        for pi_d in (0.15, 0.20, 0.30, 0.40, 0.50):
            for deff in (1.0, 1.5, 2.0, 3.0):
                for elig in (0.40, 0.53, 0.70):
                    n_elig = n_eligible_paired_rate_ni(
                        margin=margin, pi_discordant=pi_d, power=power
                    )
                    n_elig_eff = n_elig * deff  # inflate for clustering
                    n_pairs = n_elig_eff / elig
                    # entities ≈ 2 * pairs if disjoint endpoints (approx; yield <1)
                    n_entities = n_pairs * 2 / 0.9  # allow some unused
                    scenarios.append(
                        {
                            "power": power,
                            "pi_discordant": pi_d,
                            "design_effect": deff,
                            "eligibility_rate": elig,
                            "n_eligible": math.ceil(n_elig_eff),
                            "n_total_pairs": math.ceil(n_pairs),
                            "approx_test_entities": math.ceil(n_entities),
                        }
                    )

    # Highlight recommended planning row: 90% power, mid discordance, DEFF 2, elig 0.53
    key = next(
        s
        for s in scenarios
        if s["power"] == 0.90
        and s["pi_discordant"] == 0.30
        and s["design_effect"] == 2.0
        and s["eligibility_rate"] == 0.53
    )
    # Conservative planning: 90%, pi_d=0.4, DEFF=2.5~3, elig=0.5
    cons = next(
        s
        for s in scenarios
        if s["power"] == 0.90
        and s["pi_discordant"] == 0.40
        and s["design_effect"] == 3.0
        and s["eligibility_rate"] == 0.40
    )
    out = {
        "estimand": "paired rate difference (composed - direct)",
        "noninferiority_margin": margin,
        "alpha": 0.05,
        "one_sided": True,
        "assumptions": [
            "Normal approximation to paired Bernoulli difference",
            "Under equal rates, σ² ≈ π_discordant (McNemar-style discordance)",
            "Development n=16 too small to estimate π_discordant; sensitivity over 0.15–0.50",
            "Design effect inflates eligible-n for geographic/answer clustering",
            "Eligibility independent of treatment contrast for sizing (optimistic)",
            "Does not include multiplicity or joint margin+rate gates",
        ],
        "recommended_planning": key,
        "conservative_planning": cons,
        "scenarios": scenarios,
    }
    path = Path("experiments/003a/power_rate_ni_scenarios.json")
    path.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps({"recommended": key, "conservative": cons, "out": str(path)}, indent=2))


if __name__ == "__main__":
    main()
