"""Mandatory power / sample-size gate helpers (post-development, pre-test).

Do not choose the minimum detectable effect to match observed development gains.
User must approve the scientifically meaningful minimum primary contrast first.
"""
from __future__ import annotations

import math


def required_n_paired(delta: float, sigma: float, power: float = 0.8, alpha: float = 0.05) -> int:
    """Normal approximation for one-sample/paired t on mean contrast.

    n ≈ ((z_{1-α/2} + z_{power}) * σ / δ)^2
    """
    if delta <= 0 or sigma <= 0:
        raise ValueError("delta and sigma must be positive")
    # Approximate normal quantiles
    z_alpha = 1.959963984540054  # ~N^{-1}(0.975)
    z_power = {0.8: 0.841621233572914, 0.9: 1.2815515655446004}[power]
    n = ((z_alpha + z_power) * sigma / delta) ** 2
    return math.ceil(n)


def entities_for_eligible_pairs(
    eligible_pairs_needed: int,
    eligibility_rate: float,
    test_fraction: float = 0.20,
    pair_yield: float = 0.5,
) -> int:
    """Rough translation from eligible pairs to total curated entities.

    pair_yield≈0.5 for disjoint pairing without replacement within a split.
    """
    if not 0 < eligibility_rate <= 1 or not 0 < test_fraction <= 1 or pair_yield <= 0:
        raise ValueError("invalid rates")
    test_entities = eligible_pairs_needed / (eligibility_rate * pair_yield)
    return math.ceil(test_entities / test_fraction)
