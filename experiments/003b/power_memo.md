# 003b power and capacity memo (corrected)

**Gate:** two-sided 95% percentile LB (2.5th) of primary paired surplus
`D_i=(G_299−S_299)−0.9·(G_full−S_full)` > 0, plus mandatory within / full / compressed-vs-shuffled gates.  
**Frozen candidate:** rank **299** (`R_r`).  
**Source:** archived development run `runs/dev_1796133074363762000` (independent recompute PASS).

## Estimand correction
Previous refresh incorrectly powered raw intervention gains (raw full mean ≈ 2.470).  
Primary full mean is ≈ **0.598**; primary surplus mean ≈ **0.350**, SD ≈ **0.679**.  
Common-null surplus (descriptive) mean ≈ 0.055 — **not** the primary power target.

## Empirical development summary (n=129)
| Quantity | Value |
|---|---:|
| mean D (primary surplus) | 0.3500 |
| sd D | 0.6794 |
| mean full primary | 0.5978 |
| mean compressed primary | 0.8881 |
| observed compressed/full primary ratio | 1.486 |

**Selection optimism:** development observed >100% adjusted retention at the only passing rank after selection — do **not** treat that as a planning truth.

## Planning cells (eligible n, 90% power, normal approx, two-sided α≈0.05)
| Label | full primary mean | true r | surplus mean | sd D | n eligible |
|---|---:|---:|---:|---:|---:|
| Optimistic recommended | 0.598 | 1.0 | 0.0598 | 0.679 | **1358** |
| Conservative | 0.299 | 0.95 | 0.0149 | 1.019 | **48863** |

See `power_retention_scenarios.json` for full grid, design-effect translations, dependence summaries and essential-gate power.

## Held-out capacity
| Item | Value |
|---|---|
| Test pairs (frozen) | **173** |
| Dev eligibility rate | 0.746 |
| Shared-answer DE proxy | 1.062 |
| Confirmatory feasible under optimistic recommended? | **False** |

## Decision (prospective)
1. **Do not weaken** the 90% retention gate.  
2. **Do not expand** the frozen test pool without human review of this corrected power + curation proposal.  
3. Default proposal: **prospectively exploratory held-out** (`claim_mode=exploratory`, `confirmatory_success=false`) with the same gates, unless expansion is explicitly approved.  
4. Sealed implementation is prepared and fail-closed (`sealed_test_approved=false`).

Expansion sketch (not executed): {
  "execute_expansion_now": false,
  "preserve_existing_splits": true,
  "target_additional_test_pairs_if_confirmatory": 244142,
  "suggested_sources": [
    "Wikidata admin-capital entities geographically diverse, disjoint from 001/001b/002/003a/003b pools",
    "Canonical IDs + aliases; answer-identity dedup; region balance"
  ],
  "leakage_checks_required": [
    "overlap vs experiments/001*,002*,003a*,003b entities/subjects/answers",
    "no reuse of calibration/development indices or pair endpoints"
  ],
  "compute_estimate_seconds_per_pair_proxy": 5.134793815686721,
  "compute_estimate_note": "Based on development pair_eval_seconds/n_eligible; sealed single-rank should be cheaper than 6-rank development.",
  "if_infeasible": {
    "claim_mode": "exploratory",
    "retention_gate": 0.9,
    "confirmatory_success": false,
    "message": "Run held-out evaluation as prospective exploratory with identical 90% gate; do not relax thresholds."
  }
}
