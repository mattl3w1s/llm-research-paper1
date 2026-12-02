# 003c power / capacity memo (readiness-corrected)

## Gate
Primary power target: **LB(Δ) > 0.05**, where Δ = mean(I_aligned − I_union) and LB is the 2.5th percentile of the two-sided 95% bootstrap (or documented small-n sensitivity).  
Not “detect Δ>0 plus point estimate >0.05”.

## Variance model
For paired binary D: Var(D) ≈ p_discordant − Δ²; effect above margin = Δ − 0.05.  
Monte Carlo approximates the LB>0.05 gate under independent Bernoulli margins (see `power_recovery_scenarios.json`).

## Pool (unchanged)
615 answer-disjoint entities; cal 369 / dev 123 / test 123; map_calibration_n=300.

## Result
Conservative held-out cells (≤10% eligibility, ≤10% aligned vs ≤2% control) do **not** reach 90% power for LB(Δ)>0.05.  
**claim_mode = exploratory**. No sample expansion in this assignment. Thresholds unchanged.

## Near-boundary
Zero/near-zero Δ cells and tiny n are reported; bootstrap may collapse with zero discordant pairs — small-sample sensitivity required in analysis.
