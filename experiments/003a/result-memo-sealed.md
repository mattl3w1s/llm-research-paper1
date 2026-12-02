# 003a sealed confirmatory result memo

**Date:** 2026-11-30 (America/Chicago)  
**Run / archive:** `experiments/003a/runs/test_1796097257131362000`  
**Audit:** `experiments/003a/audits/test_1796097257131362000_20261201T044845Z` (verdict PASS)  
**Elapsed:** 3172 s (~0.88 h)

## Frozen configuration
- Layers: -9 / -5 / -13
- Scale: Frobenius; map_cal n=300
- Dataset sha256: `9e378278eaf005f0f71bf1e012482b1fc7d2d65542fd05f864f04bf6bfa4948b`
- Freeze sha256: `cf929e02dbaabe2ad0827387a97b45b4ffd20c3b1f3c3967af90d6df4f6430b1`

## Sample
| Item | Value |
|---|---|
| Test pairs | 2376 |
| Eligible | 1835 (77.2%) |
| Attrition | 0 |

## Decision
| Claim | Result |
|---|---|
| Status | **pass** |
| Scientific transitivity success | **True** |
| Within-C / direct / composed causal | True / True / True |
| Rate NI pass (10pp) | True |
| Margin harm excluded (LB>-0.5) | True |
| Cluster-robust fragile | **True** |
| Reasons | ['cluster_robust_fragile'] |

### Interpretation
1. **Statistical NI:** composed−direct rate one-sided LB -0.0065 > −0.10 — **pass**.
2. **Causal transfer:** within-C, direct, and composed primary LBs > 0 — **pass**.
3. **Geographic robustness:** essential cluster schemes mark the result **fragile** — report as qualified success.

## Primary estimand table
| Estimand | Mean | 95% CI (two-sided) | Gate |
|---|---:|---|---|
| Within-C gain | 3.3570 | [3.1417, 3.5739] | LB>0 |
| Direct primary | 0.1728 | [0.0844, 0.2609] | LB>0 |
| Composed primary | 0.2843 | [0.1976, 0.3706] | LB>0 |
| Paired margin diff | 0.0911 | [0.0456, 0.1357] | descriptive LB>-0.5 |
| Rate diff (composed−direct) | -0.0022 | two-sided [-0.0071, 0.0027]; one-sided LB -0.0065 | NI if one-sided LB>-0.10 |

## Rates
| Rate | Value |
|---|---:|
| Direct two-choice | 0.0610 |
| Composed two-choice | 0.0589 |
| Difference | -0.0022 |
| Discordance π | 0.0120 |

## Fragile bits
```json
{
  "within_c": {
    "donor_region": true,
    "recipient_region": true,
    "shared_answer_component": true
  },
  "direct_primary": {
    "donor_region": false,
    "recipient_region": false,
    "shared_answer_component": true
  },
  "composed_primary": {
    "donor_region": false,
    "recipient_region": true,
    "shared_answer_component": true
  },
  "rate_ni": {
    "donor_region": true,
    "recipient_region": true,
    "shared_answer_component": true
  }
}
```

## Retained failures
Failed first launch `artifacts/transitivity/test_1796097238147462000` (null unrelated_index) retained; fix landed before this campaign.

## Next
Stop for review of 003a before beginning 003b. Publication checkpoint remains after 003c.
